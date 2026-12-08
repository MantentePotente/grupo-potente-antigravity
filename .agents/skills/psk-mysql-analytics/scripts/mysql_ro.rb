#!/usr/bin/env ruby
# Read-only, non-locking MySQL wire-protocol client in pure Ruby stdlib.
# Enforces READ UNCOMMITTED + READ ONLY session and rejects any non-read statements.

require 'socket'
require 'digest/sha1'
require 'digest/sha2'
require 'openssl'
require 'json'

class MySQLReadOnlyClient
  CLIENT_LONG_PASSWORD     = 0x00000001
  CLIENT_FOUND_ROWS        = 0x00000002
  CLIENT_LONG_FLAG         = 0x00000004
  CLIENT_CONNECT_WITH_DB   = 0x00000008
  CLIENT_PROTOCOL_41       = 0x00000200
  CLIENT_SECURE_CONNECTION = 0x00008000
  CLIENT_PLUGIN_AUTH       = 0x00080000

  COM_QUERY = 0x03
  COM_QUIT  = 0x01

  def initialize(host:, port: 3306, user:, password:, database: nil, timeout: 15)
    @host = host
    @port = port
    @user = user
    @password = password
    @database = database
    @timeout = timeout
    @sock = nil
    @seq = 0
  end

  def connect
    @sock = Socket.tcp(@host, @port, connect_timeout: @timeout)
    pkt = read_packet
    parse_handshake(pkt)
    authenticate
    # Enforce non-locking and read-only session
    raw_query("SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED")
    raw_query("SET SESSION TRANSACTION READ ONLY") rescue nil
    self
  end

  def close
    if @sock && !@sock.closed?
      write_packet([COM_QUIT].pack("C"), 0) rescue nil
      @sock.close rescue nil
    end
  end

  def query(sql)
    stripped = sql.strip.gsub(/\A\/\*.*?\*\/\s*/m, '')
    unless stripped =~ /\A(SELECT|SHOW|DESCRIBE|DESC|EXPLAIN)\b/i
      raise "Blocked non-read query: #{sql}"
    end
    raw_query(sql)
  end

  private

  def read_exact(n)
    buf = "".b
    while buf.bytesize < n
      chunk = @sock.read(n - buf.bytesize)
      raise "EOF reading from MySQL server" if chunk.nil? || chunk.empty?
      buf << chunk
    end
    buf
  end

  def read_packet
    header = read_exact(4)
    b0, b1, b2, seq = header.unpack("CCCC")
    len = b0 | (b1 << 8) | (b2 << 16)
    @seq = seq + 1
    payload = read_exact(len)
    while len == 0xffffff
      h2 = read_exact(4)
      b0, b1, b2, seq = h2.unpack("CCCC")
      len = b0 | (b1 << 8) | (b2 << 16)
      @seq = seq + 1
      payload << read_exact(len)
    end
    payload
  end

  def write_packet(payload, seq = @seq)
    len = payload.bytesize
    header = [len & 0xff, (len >> 8) & 0xff, (len >> 16) & 0xff, seq & 0xff].pack("CCCC")
    @sock.write(header + payload)
    @seq = (seq + 1) & 0xff
  end

  def parse_handshake(pkt)
    @proto_version = pkt.getbyte(0)
    raise "Error packet on handshake: #{pkt[1..-1]}" if @proto_version == 0xff
    pos = 1
    end_ver = pkt.index("\x00".b, pos)
    @server_version = pkt.byteslice(pos, end_ver - pos)
    pos = end_ver + 1
    @conn_id = pkt.byteslice(pos, 4).unpack1("V")
    pos += 4
    auth_data_1 = pkt.byteslice(pos, 8)
    pos += 8
    pos += 1 # filler
    cap_low = pkt.byteslice(pos, 2).unpack1("v")
    pos += 2
    @charset = pkt.getbyte(pos)
    pos += 1
    @status_flags = pkt.byteslice(pos, 2).unpack1("v")
    pos += 2
    cap_high = pkt.byteslice(pos, 2).unpack1("v")
    pos += 2
    @server_caps = cap_low | (cap_high << 16)
    auth_plugin_data_len = pkt.getbyte(pos) || 0
    pos += 1
    pos += 10 # reserved
    auth_data_2 = "".b
    if (@server_caps & CLIENT_SECURE_CONNECTION) != 0
      len2 = [13, auth_plugin_data_len - 8].max
      raw_part2 = pkt.byteslice(pos, len2)
      pos += len2
      auth_data_2 = raw_part2.byteslice(0, 12)
    end
    @scramble = (auth_data_1 + auth_data_2).byteslice(0, 20)
    @auth_plugin = "mysql_native_password"
    if (@server_caps & CLIENT_PLUGIN_AUTH) != 0 && pos < pkt.bytesize
      end_plug = pkt.index("\x00".b, pos)
      @auth_plugin = end_plug ? pkt.byteslice(pos, end_plug - pos) : pkt.byteslice(pos..-1)
    end
  end

  def xor_bytes(a, b)
    a.bytes.zip(b.bytes).map { |x, y| x ^ y }.pack("C*")
  end

  def scramble_native(password, scramble)
    return "".b if password.nil? || password.empty?
    stage1 = Digest::SHA1.digest(password)
    stage2 = Digest::SHA1.digest(stage1)
    stage3 = Digest::SHA1.digest(scramble.byteslice(0, 20) + stage2)
    xor_bytes(stage1, stage3)
  end

  def scramble_caching_sha2(password, scramble)
    return "".b if password.nil? || password.empty?
    d1 = Digest::SHA256.digest(password)
    d2 = Digest::SHA256.digest(d1)
    d3 = Digest::SHA256.digest(d2 + scramble.byteslice(0, 20))
    xor_bytes(d1, d3)
  end

  def authenticate
    caps = CLIENT_LONG_PASSWORD | CLIENT_FOUND_ROWS | CLIENT_LONG_FLAG |
           CLIENT_PROTOCOL_41 | CLIENT_SECURE_CONNECTION | CLIENT_PLUGIN_AUTH
    caps |= CLIENT_CONNECT_WITH_DB if @database && !@database.empty?

    auth_resp = case @auth_plugin
                when "caching_sha2_password"
                  scramble_caching_sha2(@password, @scramble)
                else
                  @auth_plugin = "mysql_native_password"
                  scramble_native(@password, @scramble)
                end

    pkt = "".b
    pkt << [caps, 0x01000000, 45].pack("VVC") # 45 = utf8mb4_general_ci
    pkt << ("\x00".b * 23)
    pkt << @user.b << "\x00".b
    pkt << [auth_resp.bytesize].pack("C") << auth_resp
    if (caps & CLIENT_CONNECT_WITH_DB) != 0
      pkt << @database.b << "\x00".b
    end
    pkt << @auth_plugin.b << "\x00".b

    write_packet(pkt, @seq)
    resp = read_packet
    handle_auth_response(resp)
  end

  def handle_auth_response(resp)
    tag = resp.getbyte(0)
    if tag == 0x00
      return true
    elsif tag == 0xff
      raise_err_packet(resp)
    elsif tag == 0xfe
      pos = 1
      end_plug = resp.index("\x00".b, pos)
      new_plugin = resp.byteslice(pos, end_plug - pos)
      new_scramble = resp.byteslice(end_plug + 1, 20)
      @scramble = new_scramble
      out = case new_plugin
            when "mysql_native_password"
              scramble_native(@password, new_scramble)
            when "caching_sha2_password"
              scramble_caching_sha2(@password, new_scramble)
            when "mysql_clear_password"
              @password.b + "\x00".b
            else
              raise "Unsupported auth plugin switch: #{new_plugin}"
            end
      write_packet(out, @seq)
      resp2 = read_packet
      handle_auth_response(resp2)
    else
      raise "Unexpected auth packet tag: 0x#{tag.to_s(16)}"
    end
  end

  def raise_err_packet(pkt)
    code = pkt.byteslice(1, 2).unpack1("v")
    msg = pkt.byteslice(3..-1)
    if msg.getbyte(0) == 0x23
      state = msg.byteslice(1, 5)
      text = msg.byteslice(6..-1)
      raise "MySQL Error #{code} (#{state}): #{text}"
    else
      raise "MySQL Error #{code}: #{msg}"
    end
  end

  def read_lenenc_int(buf, pos)
    first = buf.getbyte(pos)
    return [nil, pos + 1] if first == 0xfb
    if first < 0xfb
      [first, pos + 1]
    elsif first == 0xfc
      [buf.byteslice(pos + 1, 2).unpack1("v"), pos + 3]
    elsif first == 0xfd
      b0, b1, b2 = buf.byteslice(pos + 1, 3).unpack("CCC")
      [b0 | (b1 << 8) | (b2 << 16), pos + 4]
    elsif first == 0xfe
      [buf.byteslice(pos + 1, 8).unpack1("Q<"), pos + 9]
    else
      raise "Invalid lenenc int byte: 0x#{first.to_s(16)}"
    end
  end

  def read_lenenc_str(buf, pos)
    len, pos = read_lenenc_int(buf, pos)
    return [nil, pos] if len.nil?
    str = buf.byteslice(pos, len).force_encoding("UTF-8")
    [str, pos + len]
  end

  def raw_query(sql)
    write_packet([COM_QUERY].pack("C") + sql.b, 0)
    resp = read_packet
    tag = resp.getbyte(0)
    if tag == 0x00
      return { status: "OK", columns: [], rows: [] }
    elsif tag == 0xff
      raise_err_packet(resp)
    end

    col_count, _ = read_lenenc_int(resp, 0)
    columns = []
    col_count.times do
      col_pkt = read_packet
      pos = 0
      _catalog, pos = read_lenenc_str(col_pkt, pos)
      _schema, pos  = read_lenenc_str(col_pkt, pos)
      _table, pos   = read_lenenc_str(col_pkt, pos)
      _org_tbl, pos = read_lenenc_str(col_pkt, pos)
      name, pos     = read_lenenc_str(col_pkt, pos)
      _org_nm, pos  = read_lenenc_str(col_pkt, pos)
      columns << name
    end

    eof_pkt = read_packet
    raise_err_packet(eof_pkt) if eof_pkt.getbyte(0) == 0xff

    rows = []
    loop do
      row_pkt = read_packet
      first = row_pkt.getbyte(0)
      if first == 0xff
        raise_err_packet(row_pkt)
      elsif first == 0xfe && row_pkt.bytesize < 9
        break
      end
      pos = 0
      row = {}
      columns.each do |col|
        val, pos = read_lenenc_str(row_pkt, pos)
        row[col] = val
      end
      rows << row
    end

    { server_version: @server_version, columns: columns, rows: rows }
  end
end

def load_local_env_files
  workspace_root = File.expand_path("../../../..", __dir__)
  candidates = [
    File.join(workspace_root, ".env.local"),
    File.join(workspace_root, ".env"),
    File.join(__dir__, ".env.local")
  ]
  candidates.each do |path|
    next unless File.file?(path)
    File.readlines(path, encoding: "UTF-8").each do |line|
      stripped = line.strip
      next if stripped.empty? || stripped.start_with?("#")
      key, val = stripped.split("=", 2)
      next unless key && val
      key = key.strip
      val = val.strip.sub(/\A["'](.*)["']\z/, '\1')
      ENV[key] ||= val
    end
  end
end

if __FILE__ == $0
  load_local_env_files
  host = ENV["MYSQL_HOST"] || "100.80.166.47"
  port = (ENV["MYSQL_PORT"] || "3306").to_i
  user = ENV["MYSQL_USER"] || "ia_lector"
  pass = ENV["MYSQL_PASS"] || raise("Falta MYSQL_PASS en variables de entorno o en .env.local")
  db   = ENV["MYSQL_DB"]
  args = ARGV.dup
  if args[0] == "--db" && args.size >= 2
    args.shift
    db = args.shift
  end
  queries = args.empty? ? ["SHOW DATABASES"] : args

  client = MySQLReadOnlyClient.new(host: host, port: port, user: user, password: pass, database: db)
  begin
    client.connect
    if queries.size == 1
      res = client.query(queries.first)
      puts JSON.pretty_generate(res)
    else
      results = queries.map do |q|
        begin
          { query: q, result: client.query(q) }
        rescue => e
          { query: q, error: e.message }
        end
      end
      puts JSON.pretty_generate(results)
    end
  ensure
    client.close
  end
end
