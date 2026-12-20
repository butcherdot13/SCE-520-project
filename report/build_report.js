// Build the combined SCE 520 TEP report (Activities 1 and 2) as a Word file.
// Usage: node build_report.js  (reads report_data.json and the figures; writes SCE520_TEP_Report.docx)
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, LevelFormat, PageBreak, Footer, PageNumber,
  TableOfContents,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "report_data.json"), "utf8"));
const T = JSON.parse(fs.readFileSync(path.join(__dirname, "report_text.json"), "utf8"));
const FONT = "Calibri";
const W = 9638; // A4 text width in DXA with 2 cm margins (11906 - 2*1134)

// ---------- helpers
function runs(text) {
  // **bold**, *italic*, and _{sub} ^{sup} markup
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index) }));
    const s = m[0];
    if (s.startsWith("**")) out.push(new TextRun({ text: s.slice(2, -2), bold: true }));
    else if (s.startsWith("*")) out.push(new TextRun({ text: s.slice(1, -1), italics: true }));
    else if (s.startsWith("_{")) out.push(new TextRun({ text: s.slice(2, -1), subScript: true }));
    else out.push(new TextRun({ text: s.slice(2, -1), superScript: true }));
    last = m.index + s.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last) }));
  return out;
}
const P = (t, o = {}) => new Paragraph({ children: runs(t), spacing: { after: 120, line: 276 },
  alignment: o.align || AlignmentType.JUSTIFIED, ...o.extra });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const B = (t, lvl = 0) => new Paragraph({ numbering: { reference: "bul", level: lvl }, children: runs(t),
  spacing: { after: 60 } });
const N = (t) => new Paragraph({ numbering: { reference: "num", level: 0 }, children: runs(t),
  spacing: { after: 60 } });
const Cap = (t) => new Paragraph({ children: runs(t), spacing: { before: 60, after: 200 },
  alignment: AlignmentType.LEFT, style: "Caption" });
const border = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const borders = { top: border, bottom: border, left: border, right: border };

function table(header, rows, widths, opts = {}) {
  const tot = widths.reduce((a, b) => a + b, 0);
  const sz = opts.size || 17;
  const cell = (txt, i, head) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA },
    shading: head ? { fill: "DCE6F0", type: ShadingType.CLEAR } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: [new Paragraph({ alignment: i === 0 || opts.left ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: runsSized(String(txt), sz, head) })],
  });
  return new Table({
    width: { size: tot, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, i, true)) })]
      .concat(rows.map(r => new TableRow({ children: r.map((c, i) => cell(c, i, false)) }))),
  });
}
function runsSized(text, size, bold) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})/g;
  let last = 0, m;
  const mk = (t, o = {}) => new TextRun({ text: t, size, bold: bold || o.bold, italics: o.it,
    subScript: o.sub, superScript: o.sup });
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(mk(text.slice(last, m.index)));
    const s = m[0];
    if (s.startsWith("**")) out.push(mk(s.slice(2, -2), { bold: true }));
    else if (s.startsWith("*")) out.push(mk(s.slice(1, -1), { it: true }));
    else if (s.startsWith("_{")) out.push(mk(s.slice(2, -1), { sub: true }));
    else out.push(mk(s.slice(2, -1), { sup: true }));
    last = m.index + s.length;
  }
  if (last < text.length) out.push(mk(text.slice(last)));
  return out;
}
function img(rel, widthIn) {
  const file = path.join(ROOT, rel);
  const buf = fs.readFileSync(file);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const wpx = widthIn * 96;
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120 },
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: wpx, height: wpx * h / w } })] });
}

// ---------- content from report_text.json: an array of blocks
function render(blocks) {
  const out = [];
  for (const b of blocks) {
    switch (b.t) {
      case "h1": out.push(H1(b.x)); break;
      case "h2": out.push(H2(b.x)); break;
      case "h3": out.push(H3(b.x)); break;
      case "p": out.push(P(b.x)); break;
      case "b": out.push(B(b.x, b.l || 0)); break;
      case "n": out.push(N(b.x)); break;
      case "cap": out.push(Cap(b.x)); break;
      case "img": out.push(img(b.f, b.w || 6.3)); break;
      case "pb": out.push(new Paragraph({ children: [new PageBreak()] })); break;
      case "eq": out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
        children: runs(b.x) })); break;
      case "table": {
        const tb = b.data ? D[b.data] : b;
        out.push(table(tb.header, tb.rows, tb.widths, { size: b.size, left: b.left }));
        break;
      }
      case "toc": out.push(new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" })); break;
      case "title":
        out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 1800, after: 240 },
          children: [new TextRun({ text: b.x, bold: true, size: 40, font: FONT })] }));
        break;
      case "sub":
        out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
          children: [new TextRun({ text: b.x, size: 26, font: FONT })] }));
        break;
      default: throw new Error("unknown block " + b.t);
    }
  }
  return out;
}

const doc = new Document({
  creator: "SCE 520 student", title: "SCE 520 TEP project report",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "1F3864" },
        paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 25, bold: true, color: "1F3864" },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, italics: true },
        paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 2 } },
      { id: "Caption", name: "Caption", basedOn: "Normal", next: "Normal",
        run: { font: FONT, size: 18, color: "333333" }, paragraph: { spacing: { after: 200 } } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [
      { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
      { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 1080, hanging: 270 } } } }] },
    { reference: "num", levels: [
      { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 },
      margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })] }) },
    children: render(T),
  }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(path.join(ROOT, "SCE520_TEP_Report.docx"), buf);
  console.log("written");
});
