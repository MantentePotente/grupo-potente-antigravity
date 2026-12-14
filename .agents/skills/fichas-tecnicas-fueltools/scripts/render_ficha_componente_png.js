#!/usr/bin/env osascript -l JavaScript
// Renders an official Fueltools Component Technical Datasheet PNG (Variante B, 2000x1080, 300 DPI)
// Exact FT-NOR-TEC-001 visual DNA matching the approved horizontal injector datasheet.
// Usage: osascript -l JavaScript render_ficha_componente_png.js <config.json> <output.png>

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

function getFont(size, weight, fontFamily) {
  var font = null;
  if (fontFamily === "Menlo") {
    font = $.NSFont.fontWithNameSize(weight === "bold" ? "Menlo-Bold" : "Menlo-Regular", size);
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
  return font;
}

function drawText(str, x, yFromTop, size, weight, colorHex, align, fontFamily, H) {
  var font = getFont(size, weight, fontFamily);
  var attrs = $.NSMutableDictionary.dictionary;
  attrs.setObjectForKey(font, $.NSFontAttributeName);
  attrs.setObjectForKey(makeColor(colorHex), $.NSForegroundColorAttributeName);
  var nsStr = $.NSString.stringWithString(String(str));
  var sz = nsStr.sizeWithAttributes(attrs);
  var drawX = x;
  if (align === "right") drawX = x - sz.width;
  else if (align === "center") drawX = x - sz.width / 2.0;
  var drawY = H - yFromTop - sz.height;
  nsStr.drawAtPointWithAttributes($.NSMakePoint(drawX, drawY), attrs);
  return sz.width;
}

function drawWrappedText(str, x, yFromTop, maxW, maxH, size, weight, colorHex, fontFamily, H) {
  var font = getFont(size, weight, fontFamily);
  var pStyle = $.NSMutableParagraphStyle.alloc.init;
  pStyle.setLineSpacing(4);
  var attrs = $.NSMutableDictionary.dictionary;
  attrs.setObjectForKey(font, $.NSFontAttributeName);
  attrs.setObjectForKey(makeColor(colorHex), $.NSForegroundColorAttributeName);
  attrs.setObjectForKey(pStyle, $.NSParagraphStyleAttributeName);
  var nsStr = $.NSString.stringWithString(String(str));
  var rect = $.NSMakeRect(x, H - yFromTop - maxH, maxW, maxH);
  nsStr.drawInRectWithAttributes(rect, attrs);
}

function drawRect(x, yTop, w, h, colorHex, H) {
  makeColor(colorHex).setFill;
  $.NSRectFill($.NSMakeRect(x, H - yTop - h, w, h));
}

function drawRoundedBox(x, yTop, w, h, r, fillHex, strokeHex, lineW, H) {
  var path = $.NSBezierPath.bezierPathWithRoundedRectXRadiusYRadius($.NSMakeRect(x, H - yTop - h, w, h), r, r);
  if (fillHex) { makeColor(fillHex).setFill; path.fill; }
  if (strokeHex) { makeColor(strokeHex).setStroke; path.setLineWidth(lineW || 1.5); path.stroke; }
}

function drawImageFit(path, boxX, boxYTop, boxW, boxH, H) {
  var img = $.NSImage.alloc.initWithContentsOfFile(path);
  if (!img || img.isNil()) {
    console.log("WARN: missing image " + path);
    return;
  }
  var iw = img.size.width, ih = img.size.height;
  var ar = iw / ih;
  var dw = boxW, dh = boxH;
  if (ar > boxW / boxH) { dh = boxW / ar; } else { dw = boxH * ar; }
  var dx = boxX + (boxW - dw) / 2.0;
  var dyTop = boxYTop + (boxH - dh) / 2.0;
  img.drawInRectFromRectOperationFraction($.NSMakeRect(dx, H - dyTop - dh, dw, dh), $.NSZeroRect, $.NSCompositingOperationSourceOver, 1.0);
}

function run(argv) {
  if (argv.length < 2) {
    console.log("Usage: osascript -l JavaScript render_ficha_componente_png.js <config.json> <output.png>");
    $.exit(1);
  }
  var raw = $.NSString.stringWithContentsOfFileEncodingError(argv[0], $.NSUTF8StringEncoding, null);
  var cfg = JSON.parse(ObjC.unwrap(raw));
  var meta = cfg.meta || {};
  var specs = cfg.specs || [];
  var paths = cfg.asset_paths || {};
  var logoPath = cfg.logo_path || ".agents/skills/fichas-tecnicas-fueltools/resources/logo_fueltools.png";

  var codeUp = String(meta.code || "FUELTOOLS").toUpperCase();
  var catUp  = String(meta.category || "COMPONENTE DE INYECCIÓN").toUpperCase();
  var subUp  = String(meta.subcategory || "MF · MICROFILTRO").toUpperCase();
  var badgeUp = String(meta.badge || "MF").toUpperCase();

  var W = 2000, H = 1080;
  var canvasImg = $.NSImage.alloc.initWithSize($.NSMakeSize(W, H));
  canvasImg.lockFocus;

  drawRect(0, 0, W, H, "#FFFFFF", H);

  // Header Left: Logo + Divider + Title + Pill
  drawImageFit(logoPath, 70, 24, 118, 118, H);
  drawRect(212, 34, 2, 98, "#D4D4D8", H);
  drawText("FICHA TÉCNICA · FT-NOR-TEC-001", 238, 40, 18, "bold", "#737373", "left", null, H);
  var catW = drawText(catUp, 238, 72, 46, "light", "#171717", "left", null, H);

  var pillX = 238 + catW + 22;
  if (pillX < 1340) {
    var pFont = getFont(16, "bold", null);
    var pAttrs = $.NSMutableDictionary.dictionary;
    pAttrs.setObjectForKey(pFont, $.NSFontAttributeName);
    var pSz = $.NSString.stringWithString(subUp).sizeWithAttributes(pAttrs);
    drawRoundedBox(pillX, 86, pSz.width + 24, 30, 6, "#F5F5F5", "#D4D4D8", 1.5, H);
    drawText(subUp, pillX + 12, 91, 16, "bold", "#404040", "left", null, H);
  }

  // Header Right: Official Code
  drawText("N.º DE PARTE OFICIAL", W - 70, 38, 16, "bold", "#737373", "right", null, H);
  var codeW = drawText(codeUp, W - 70, 62, 62, "bold", "#171717", "right", null, H);
  drawRect(W - 70 - codeW - 22, 74, 8, 52, "#DF0A15", H);

  // Header divider + Outer technical border
  drawRect(70, 158, W - 140, 4, "#171717", H);
  drawRoundedBox(70, 190, W - 140, 790, 10, null, "#D4D4D8", 2.0, H);

  // =========================================================
  // COLUMN 1 (Left, x: 106..680): ESPECIFICACIONES TÉCNICAS
  // =========================================================
  drawText("ESPECIFICACIONES TÉCNICAS", 106, 214, 16, "bold", "#737373", "left", null, H);
  drawText(meta.title || "", 106, 244, 28, "bold", "#171717", "left", null, H);
  drawRect(106, 286, 560, 2.5, "#DF0A15", H);

  // Dimensions highlight cards (3 mini metric boxes if provided)
  var dimsCards = cfg.dims_cards || [];
  var curY = 308;
  if (dimsCards.length > 0) {
    var cw = Math.floor((560 - (dimsCards.length - 1) * 14) / dimsCards.length);
    for (var i = 0; i < dimsCards.length; i++) {
      var cx = 106 + i * (cw + 14);
      drawRoundedBox(cx, curY, cw, 82, 8, "#FAFAFA", "#E5E7EB", 1.5, H);
      drawText(String(dimsCards[i].label || "").toUpperCase(), cx + 14, curY + 12, 13, "bold", "#737373", "left", null, H);
      drawText(String(dimsCards[i].value || ""), cx + 14, curY + 38, 24, "bold", "#171717", "left", "Menlo", H);
    }
    curY += 104;
  }

  // Spec rows
  for (var s = 0; s < specs.length; s++) {
    var sp = specs[s];
    drawText(String(sp.label || "").toUpperCase(), 106, curY, 13, "bold", "#737373", "left", null, H);
    var boxTxtH = sp.extra_tall ? 78 : 56;
    drawWrappedText(String(sp.value || ""), 106, curY + 19, 560, boxTxtH, 18, sp.bold ? "bold" : "medium", sp.accent === "red" ? "#DF0A15" : "#171717", sp.mono ? "Menlo" : null, H);
    var stepH = sp.extra_tall ? 108 : (sp.tall ? 88 : 66);
    drawRect(106, curY + stepH - 10, 560, 1, "#E5E7EB", H);
    curY += stepH;
  }

  // Compatibility callout box at bottom of Col 1
  if (meta.compat) {
    var boxY = Math.max(curY + 8, 795);
    var boxH = 955 - boxY;
    drawRoundedBox(106, boxY, 560, boxH, 8, "#F8FAFC", "#CBD5E1", 1.5, H);
    drawRect(106, boxY, 6, boxH, "#171717", H);
    drawText("APLICACIONES Y MORFOLOGÍAS COMPATIBLES", 126, boxY + 14, 13, "bold", "#475569", "left", null, H);
    drawWrappedText(meta.compat, 126, boxY + 36, 526, boxH - 42, 16, "medium", "#1E293B", null, H);
  }

  // =========================================================
  // COLUMN 2 (Center, x: 710..1310): FOTO DE ESTUDIO PRINCIPAL
  // =========================================================
  var photoBoxX = 710, photoBoxY = 232, photoBoxS = 600;
  drawRoundedBox(photoBoxX, photoBoxY, photoBoxS, photoBoxS, 12, "#FFFFFF", "#E5E7EB", 2.0, H);
  if (paths.partClean) {
    drawImageFit(paths.partClean, photoBoxX + 20, photoBoxY + 20, photoBoxS - 40, photoBoxS - 40, H);
  }
  drawText("Estándar Visual Fueltools", photoBoxX + photoBoxS / 2.0, photoBoxY + photoBoxS + 22, 20, "medium", "#737373", "center", null, H);

  // Optional secondary mini-preview strip below caption? Keep pure clean per FT-NOR-TEC-001!

  // =========================================================
  // COLUMN 3 (Right, x: 1360..1890): PLANO 2D ACOTADO + BLOQUE ID
  // =========================================================
  drawText(meta.cad_heading || "PLANO DIMENSIONAL 2D (mm)", 1410, 214, 16, "bold", "#737373", "left", null, H);
  if (paths.cadClean) {
    drawImageFit(paths.cadClean, 1390, 240, 500, 485, H);
  }

  // Bottom-Right Identification Block
  var idX = 1410, idY = 746, idW = 480;
  drawText(codeUp, idX, idY, 50, "bold", "#171717", "left", null, H);
  drawRoundedBox(idX + idW - 72, idY + 16, 72, 32, 6, "#171717", null, 0, H);
  drawText(badgeUp, idX + idW - 36, idY + 21, 17, "bold", "#FFFFFF", "center", null, H);
  drawRect(idX, idY + 64, idW, 3.5, "#171717", H);

  var idRows = cfg.id_rows || [];
  for (var r = 0; r < idRows.length; r++) {
    var ry = idY + 80 + r * 30;
    drawText(idRows[r].label || "", idX, ry, 19, "regular", "#737373", "left", null, H);
    drawText(idRows[r].value || "", idX + idW, ry, idRows[r].mono ? 17 : 19, idRows[r].bold ? "bold" : "medium", idRows[r].accent === "red" ? "#DF0A15" : "#171717", "right", idRows[r].mono ? "Menlo" : null, H);
  }

  // Corporate Black Footer Bar
  drawRect(70, 1004, W - 140, 48, "#171717", H);
  drawText("FUELTOOLS C.A. · BANCO DE DATOS TÉCNICO", 96, 1016, 18, "bold", "#FFFFFF", "left", null, H);
  drawText("FT-NOR-TEC-001 · " + codeUp, W - 96, 1016, 18, "bold", "#FFFFFF", "right", "Menlo", H);

  canvasImg.unlockFocus;
  var rep = $.NSBitmapImageRep.imageRepWithData(canvasImg.TIFFRepresentation);
  var pngData = rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $());
  pngData.writeToFileAtomically(argv[1], true);
  console.log("Rendered Component Datasheet PNG: " + argv[1] + " (" + W + "x" + H + ")");
}
