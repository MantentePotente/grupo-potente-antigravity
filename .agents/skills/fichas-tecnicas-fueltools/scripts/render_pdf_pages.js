#!/usr/bin/env osascript -l JavaScript
// Render selected 1-indexed pages from a PDF to PNG using native macOS PDFKit (zero dependencies).
// Usage: osascript -l JavaScript render_pdf_pages.js <pdfPath> <outDir> <pagesCommaSep> [scale=2.0]

ObjC.import("PDFKit");
ObjC.import("AppKit");
ObjC.import("Foundation");
ObjC.import("stdlib");

function run(argv) {
  if (argv.length < 3) {
    console.log("Usage: osascript -l JavaScript render_pdf_pages.js <pdfPath> <outDir> <page1,page2,...> [scale]");
    $.exit(1);
  }
  var pdfPath = argv[0];
  var outDir = argv[1];
  var pagesRaw = argv[2].split(",");
  var scale = argv.length >= 4 ? parseFloat(argv[3]) : 2.0;

  $.NSFileManager.defaultManager.createDirectoryAtPathWithIntermediateDirectoriesAttributesError(outDir, true, $(), null);

  var url = $.NSURL.fileURLWithPath(pdfPath);
  var doc = $.PDFDocument.alloc.initWithURL(url);
  if (!doc || doc.isNil()) {
    console.log("Error: could not open PDF at " + pdfPath);
    $.exit(1);
  }

  var count = doc.pageCount;
  console.log("PDF pages: " + count);

  for (var i = 0; i < pagesRaw.length; i++) {
    var p = parseInt(pagesRaw[i].trim(), 10);
    if (isNaN(p) || p < 1 || p > count) {
      console.log("Skipping invalid page: " + pagesRaw[i]);
      continue;
    }
    var page = doc.pageAtIndex(p - 1);
    var rect = page.boundsForBox($.kPDFDisplayBoxMediaBox);
    var w = Math.round(rect.size.width * scale);
    var h = Math.round(rect.size.height * scale);

    var img = $.NSImage.alloc.initWithSize($.NSMakeSize(w, h));
    img.lockFocus;
    $.NSColor.whiteColor.setFill;
    $.NSRectFill($.NSMakeRect(0, 0, w, h));
    var ctx = $.NSGraphicsContext.currentContext.CGContext;
    $.CGContextScaleCTM(ctx, scale, scale);
    page.drawWithBoxToContext($.kPDFDisplayBoxMediaBox, ctx);
    img.unlockFocus;

    var rep = $.NSBitmapImageRep.imageRepWithData(img.TIFFRepresentation);
    var png = rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $());
    var pad = p < 10 ? "0" + p : String(p);
    var outPath = outDir + "/page_" + pad + ".png";
    png.writeToFileAtomically(outPath, true);
    console.log("Saved " + outPath + " (" + w + "x" + h + ")");
  }
}
