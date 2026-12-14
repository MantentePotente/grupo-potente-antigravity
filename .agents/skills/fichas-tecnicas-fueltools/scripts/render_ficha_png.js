#!/usr/bin/env osascript -l JavaScript
// Renders an official Fueltools Technical Datasheet PNG (2000x1080, 300 DPI) from a JSON config.
// Uses native macOS AppKit/CoreGraphics (zero external dependencies).
// Usage: osascript -l JavaScript render_ficha_png.js <config.json> <output.png>

ObjC.import("AppKit");
ObjC.import("Foundation");
ObjC.import("stdlib");

function makeColor(hex) {
  hex = hex.replace("#", "");
  var r = parseInt(hex.substring(0, 2), 16) / 255.0;
  var g = parseInt(hex.substring(2, 4), 16) / 255.0;
  var b = parseInt(hex.substring(4, 6), 16) / 255.0;
  return $.NSColor.colorWithSRGBRedGreenBlueAlpha(r, g, b, 1.0);
}

function drawText(str, x, yFromTop, size, weight, colorHex, align, fontFamily, H) {
  var fontName = fontFamily || "Helvetica Neue";
  var font = null;
  if (fontFamily === "Menlo") {
    font = $.NSFont.fontWithNameSize(weight === "bold" ? "Menlo-Bold" : "Menlo-Regular", size);
  } else if (weight === "black") {
    font = $.NSFont.fontWithNameSize("HelveticaNeue-CondensedBlack", size);
    if (!font || font.isNil()) font = $.NSFont.boldSystemFontOfSize(size);
  } else if (weight === "bold") {
    font = $.NSFont.fontWithNameSize("HelveticaNeue-Bold", size);
  } else if (weight === "medium") {
    font = $.NSFont.fontWithNameSize("HelveticaNeue-Medium", size);
  } else if (weight === "light") {
    font = $.NSFont.fontWithNameSize("HelveticaNeue-Light", size);
  } else {
    font = $.NSFont.fontWithNameSize("HelveticaNeue", size);
  }
  if (!font || font.isNil()) font = $.NSFont.systemFontOfSize(size);

  var attrs = $.NSMutableDictionary.dictionary;
  attrs.setObjectForKey(font, $.NSFontAttributeName);
  attrs.setObjectForKey(makeColor(colorHex), $.NSForegroundColorAttributeName);

  var nsStr = $.NSString.stringWithString(String(str));
  var sz = nsStr.sizeWithAttributes(attrs);
  var drawX = x;
  if (align === "right") drawX = x - sz.width;
  else if (align === "center") drawX = x - sz.width / 2.0;

  // Convert top-down y to AppKit bottom-up y
  var drawY = H - yFromTop - sz.height;
  nsStr.drawAtPointWithAttributes($.NSMakePoint(drawX, drawY), attrs);
  return sz.width;
}

function drawRect(x, yTop, w, h, colorHex, H) {
  makeColor(colorHex).setFill;
  $.NSRectFill($.NSMakeRect(x, H - yTop - h, w, h));
}

function drawImageFit(path, boxX, boxYTop, boxW, boxH, H) {
  var img = $.NSImage.alloc.initWithContentsOfFile(path);
  if (!img || img.isNil()) {
    console.log("WARN: missing image " + path);
    return { x: boxX, y: boxYTop, w: boxW, h: boxH };
  }
  var iw = img.size.width;
  var ih = img.size.height;
  var ar = iw / ih;
  var dw = boxW, dh = boxH;
  if (ar > boxW / boxH) {
    dh = boxW / ar;
  } else {
    dw = boxH * ar;
  }
  var dx = boxX + (boxW - dw) / 2.0;
  var dyTop = boxYTop + (boxH - dh) / 2.0;
  var rect = $.NSMakeRect(dx, H - dyTop - dh, dw, dh);
  img.drawInRectFromRectOperationFraction(rect, $.NSZeroRect, $.NSCompositingOperationSourceOver, 1.0);
  return { x: dx, y: dyTop, w: dw, h: dh };
}

function drawPin(cx, cyTop, numStr, radius, H, withWhiteRing) {
  var cy = H - cyTop;
  if (withWhiteRing) {
    var ring = $.NSBezierPath.bezierPathWithOvalInRect($.NSMakeRect(cx - radius - 3, cy - radius - 3, (radius + 3) * 2, (radius + 3) * 2));
    makeColor("#FFFFFF").setFill;
    ring.fill;
  }
  var circle = $.NSBezierPath.bezierPathWithOvalInRect($.NSMakeRect(cx - radius, cy - radius, radius * 2, radius * 2));
  makeColor("#DF0A15").setFill;
  circle.fill;

  var font = $.NSFont.fontWithNameSize("HelveticaNeue-Bold", Math.round(radius * 1.15));
  var attrs = $.NSMutableDictionary.dictionary;
  attrs.setObjectForKey(font, $.NSFontAttributeName);
  attrs.setObjectForKey(makeColor("#FFFFFF"), $.NSForegroundColorAttributeName);
  var nsStr = $.NSString.stringWithString(String(numStr));
  var sz = nsStr.sizeWithAttributes(attrs);
  nsStr.drawAtPointWithAttributes($.NSMakePoint(cx - sz.width / 2.0, cy - sz.height / 2.0), attrs);
}

function run(argv) {
  if (argv.length < 2) {
    console.log("Usage: osascript -l JavaScript render_ficha_png.js <config.json> <output.png>");
    $.exit(1);
  }
  var cfgPath = argv[0];
  var outPath = argv[1];

  var raw = $.NSString.stringWithContentsOfFileEncodingError(cfgPath, $.NSUTF8StringEncoding, null);
  var cfg = JSON.parse(ObjC.unwrap(raw));
  var meta = cfg.meta || {};
  var parts = cfg.parts || [];
  var paths = cfg.asset_paths || {};
  var logoPath = cfg.logo_path || ".agents/skills/fichas-tecnicas-fueltools/resources/logo_fueltools.png";

  var codeUp = String(meta.code || "FUELTOOLS").toUpperCase();
  var catUp = String(meta.category || "INYECTOR DE COMBUSTIBLE").toUpperCase();
  var subUp = String(meta.subcategory || "MPI · MULTIPUNTO").toUpperCase();
  var kitsUp = String(meta.kits || "").toUpperCase();
  var badgeUp = String(meta.badge || "MPI").toUpperCase();

  var W = 2000, H = 1080;
  var canvasImg = $.NSImage.alloc.initWithSize($.NSMakeSize(W, H));
  canvasImg.lockFocus;
  var cg = $.NSGraphicsContext.currentContext.CGContext;

  // White canvas
  drawRect(0, 0, W, H, "#FFFFFF", H);

  // Top-Left: Official Fueltools Logo + Divider + Category
  drawImageFit(logoPath, 70, 24, 118, 118, H);
  drawRect(212, 34, 2, 98, "#D4D4D8", H);
  drawText("FICHA TÉCNICA · FT-NOR-TEC-001", 238, 40, 18, "bold", "#737373", "left", null, H);
  var catW = drawText(catUp, 238, 72, 46, "light", "#171717", "left", null, H);

  // Subcategory pill next to category
  var pillX = 238 + catW + 22;
  if (pillX < 1300) {
    var pillFont = $.NSFont.fontWithNameSize("HelveticaNeue-Bold", 16);
    var pillAttrs = $.NSMutableDictionary.dictionary;
    pillAttrs.setObjectForKey(pillFont, $.NSFontAttributeName);
    var pStr = $.NSString.stringWithString(subUp);
    var pSz = pStr.sizeWithAttributes(pillAttrs);
    var pBoxW = pSz.width + 24;
    var pBoxH = 30;
    var pPath = $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(pillX, H - 86 - pBoxH, pBoxW, pBoxH), 6, 6);
    makeColor("#F5F5F5").setFill; pPath.fill;
    makeColor("#D4D4D8").setStroke; pPath.setLineWidth(1.5); pPath.stroke;
    drawText(subUp, pillX + 12, 91, 16, "bold", "#404040", "left", null, H);
  }

  // Top-Right: Prominent Official Code
  drawText("N.º DE PARTE / MORFOLOGÍA", W - 70, 38, 16, "bold", "#737373", "right", null, H);
  var codeW = drawText(codeUp, W - 70, 62, 62, "bold", "#171717", "right", null, H);
  drawRect(W - 70 - codeW - 22, 74, 8, 52, "#DF0A15", H);

  // Header divider
  drawRect(70, 158, W - 140, 4, "#171717", H);

  // Clean technical outer frame
  var dashRect = $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(70, H - 190 - 790, W - 140, 790), 10, 10);
  makeColor("#D4D4D8").setStroke;
  dashRect.setLineWidth(2.0);
  dashRect.stroke;

  // Column 1: Despiece Oficial Fueltools
  drawText("DESPIECE OFICIAL FUELTOOLS", 106, 214, 16, "bold", "#737373", "left", null, H);
  var count = parts.length;
  var startY = count >= 6 ? 248 : 272;
  var availH = count >= 6 ? 710 : 650;
  var spacing = Math.min(205, Math.floor(availH / Math.max(1, count)));
  var ts = Math.min(124, spacing - 14);
  var halfTs = Math.floor(ts / 2);

  if (count > 1) {
    drawRect(128, startY + halfTs, 2.5, (count - 1) * spacing, "#D4D4D8", H);
  }

  for (var i = 0; i < count; i++) {
    var p = parts[i];
    var cy = startY + i * spacing + halfTs;
    drawPin(129, cy, String(i + 1), count >= 6 ? 17 : 19, H, false);

    // Thumbnail box
    var tx = 172, ty = cy - halfTs;
    var tPath = $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(tx, H - ty - ts, ts, ts), 8, 8);
    makeColor("#FFFFFF").setFill; tPath.fill;
    makeColor("#E5E7EB").setStroke; tPath.setLineWidth(2.0); tPath.stroke;
    if (p.imgKey && paths[p.imgKey]) {
      drawImageFit(paths[p.imgKey], tx + 6, ty + 6, ts - 12, ts - 12, H);
    }

    var pCode = String(p.code || "").toUpperCase();
    var pColor = (p.accent === "green" || pCode === "S032") ? "#047857" : "#171717";
    var textX = tx + ts + 22;
    var codeSize = count >= 6 ? 26 : 30;
    var nameSize = count >= 6 ? 18 : 20;
    var dimsSize = count >= 6 ? 16 : 18;
    var pcW = drawText(pCode, textX, cy - Math.floor(ts * 0.40), codeSize, "bold", pColor, "left", null, H);
    if (p.kitScope) {
      drawText(p.kitScope, textX + pcW + 12, cy - Math.floor(ts * 0.34), 15, "bold", "#737373", "left", null, H);
    }
    drawText(p.name || "", textX, cy - Math.floor(ts * 0.08), nameSize, "medium", "#404040", "left", null, H);
    drawText(p.dims || "", textX, cy + Math.floor(ts * 0.20), dimsSize, "regular", "#737373", "left", "Menlo", H);
  }

  // Column 2: Main Studio Photo (Clean, Zero Overlay Badges) + Caption
  var photoBoxX = 720, photoBoxY = 232, photoBoxS = 600;
  var pBox = $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(photoBoxX, H - photoBoxY - photoBoxS, photoBoxS, photoBoxS), 12, 12);
  makeColor("#FFFFFF").setFill; pBox.fill;
  makeColor("#E5E7EB").setStroke; pBox.setLineWidth(2.0); pBox.stroke;

  if (paths.injClean) {
    drawImageFit(paths.injClean, photoBoxX + 18, photoBoxY + 18, photoBoxS - 36, photoBoxS - 36, H);
  }
  drawText("Estándar Visual Fueltools", photoBoxX + photoBoxS / 2.0, photoBoxY + photoBoxS + 22, 20, "medium", "#737373", "center", null, H);

  // Column 3: 2D CAD Blueprint + Red Numbered Pins
  if (paths.cadClean) {
    var cadBox = drawImageFit(paths.cadClean, 1450, 212, 410, 515, H);
    for (var j = 0; j < count; j++) {
      var pp = parts[j];
      var px = cadBox.x + (pp.x / 100.0) * cadBox.w;
      var py = cadBox.y + (pp.y / 100.0) * cadBox.h;
      drawPin(px, py, String(j + 1), 16, H, true);
    }
  }

  // Bottom-Right Identification Block (Repeated Official Code)
  var idX = 1410, idY = 746, idW = 480;
  drawText(codeUp, idX, idY, 50, "bold", "#171717", "left", null, H);
  // Small dark MPI badge on the right of bottom code
  var bPath = $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(idX + idW - 72, H - (idY + 16) - 32, 72, 32), 6, 6);
  makeColor("#171717").setFill; bPath.fill;
  drawText(badgeUp, idX + idW - 36, idY + 21, 17, "bold", "#FFFFFF", "center", null, H);

  drawRect(idX, idY + 64, idW, 3.5, "#171717", H);

  drawText("Fabricante base:", idX, idY + 80, 19, "regular", "#737373", "left", null, H);
  drawText(meta.brand || "", idX + idW, idY + 80, 19, "bold", "#171717", "right", null, H);

  drawText("Tipo / Tobera:", idX, idY + 110, 19, "regular", "#737373", "left", null, H);
  drawText(meta.type || "", idX + idW, idY + 110, 19, "medium", "#171717", "right", null, H);

  drawText("Kits Oficiales:", idX, idY + 140, 19, "regular", "#737373", "left", null, H);
  drawText(kitsUp, idX + idW, idY + 140, 19, "bold", "#DF0A15", "right", null, H);

  drawText("Cotas clave:", idX, idY + 170, 19, "regular", "#737373", "left", null, H);
  drawText(meta.dims || "", idX + idW, idY + 170, 18, "bold", "#171717", "right", "Menlo", H);

  // Corporate Black Footer Bar
  drawRect(70, 1004, W - 140, 48, "#171717", H);
  drawText("FUELTOOLS C.A. · BANCO DE DATOS TÉCNICO", 96, 1016, 18, "bold", "#FFFFFF", "left", null, H);
  drawText("FT-NOR-TEC-001 · " + codeUp, W - 96, 1016, 18, "bold", "#FFFFFF", "right", "Menlo", H);

  canvasImg.unlockFocus;
  var tiff = canvasImg.TIFFRepresentation;
  var rep = $.NSBitmapImageRep.imageRepWithData(tiff);
  var pngData = rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $());
  pngData.writeToFileAtomically(outPath, true);
  console.log("Rendered Fueltools PNG: " + outPath + " (" + W + "x" + H + ")");
}
