// Fig. 3 Sankey: port of https://observablehq.com/@timo-diepers-ws/sankey-grid-status-quo-de
// usage: npm install && npm run build   (writes figs/Fig3_sankey.svg from data/results/sankey_data.csv)
import fs from "fs";
import { JSDOM } from "jsdom";
import * as d3base from "d3";
import * as d3s from "d3-sankey";
const d3 = { ...d3base, ...d3s };
const [csvPath, outPath, eolPath] = process.argv.slice(2);

const colors = {
  blau100: "#00549F", blau50: "#8EBAE5", schwarz75: "#646567", schwarz50: "#9C9E9F",
  magenta100: "#E30066", gelb100: "#FFED00", gelb75: "#FFF055", petrol100: "#006165", petrol50: "#7DA4A7",
  tuerkis100: "#0098A1", tuerkis50: "#89CCCF", gruen100: "#57AB27", maigruen100: "#BDCD00",
  orange100: "#F6A800", orange50: "#FDD48F", rot100: "#CC071E", rot75: "#D85C41",
  bordeaux75: "#B65256", bordeaux50: "#CD8B87", violett100: "#612158", violett75: "#834E75", lila100: "#7A6FAC",
};
const labelColorMapping = {
  "grid status quo": colors.blau100, "substations": colors.violett100, "overhead lines": colors.gruen100,
  "cables": colors.petrol100, "transformers": colors.lila100, "switchgears": colors.magenta100,
  "concrete": colors.petrol50, "aluminum": colors.orange100, "copper": colors.rot75, "iron & steel": colors.tuerkis100,
  "clinker": colors.violett75, "electricity": colors.gelb100, "aluminum (process emissions)": colors.orange50,
  "iron & steel (process emissions)": colors.tuerkis50, "coal": colors.schwarz75, "heat": colors.rot100,
  "SF6": colors.maigruen100, "transport": colors.blau50, "plastics": colors.gelb75,
  "waste treatment": colors.bordeaux50,   // new in revision (end-of-life, hatched)
};

// data: node ids carry the level, as SF6 is both a first-tier material and an emitting process
const rows = d3.csvParse(fs.readFileSync(csvPath, "utf8"), d3.autoType);
const ROOT = "grid status quo";
const components = new Set(rows.filter(r => r.target === ROOT).map(r => r.source));
const materials = new Set(rows.filter(r => components.has(r.target)).map(r => r.source));
const level = (name, asSource, target) =>
  name === ROOT ? 3 : components.has(name) && (!asSource || target === ROOT) ? 2
  : asSource && components.has(target) ? 1 : asSource ? 0 : materials.has(name) ? 1 : 0;
const links = rows.map(r => {
  const tl = level(r.target, false), sl = r.target === ROOT ? 2 : components.has(r.target) ? 1 : 0;
  return { source: `${sl}|${r.source}`, target: `${tl}|${r.target}`, value: r.value };
});
// end-of-life (R2.4): instead of a separate "end-of-life" node, the treatment of each waste is assigned to its
// material (as in Fig. 4c) and drawn hatched: waste treatment -> material -> component
if (eolPath) {
  const wasteMaterial = { polyethylene: "plastics", "mineral oil": "other materials", concrete: "concrete" };
  const eol = d3.csvParse(fs.readFileSync(eolPath, "utf8"), d3.autoType);
  for (let i = links.length - 1; i >= 0; i--)
    if (links[i].source.endsWith("|end-of-life") || links[i].target.endsWith("|end-of-life")) links.splice(i, 1);
  for (const [material, rs] of d3.group(eol, r => wasteMaterial[r.waste])) {
    links.push({ source: "0|waste treatment", target: `1|${material}`, value: d3.sum(rs, r => r.value), eol: true });
    for (const r of rs) links.push({ source: `1|${material}`, target: `2|${r.component}`, value: r.value, eol: true });
  }
}
const nodes = Array.from(new Set(links.flatMap(l => [l.source, l.target])), id => ({ id, name: id.split("|")[1] }));

const fontsize = "26px", fontsizeTitle = "32px", fontFamily = "Arial, Helvetica, sans-serif";
const width = 1600, height = 900, verticalOffset = 40, verticalOffsetTitles = 10;
const format = d3.format(",.1f");
const totalScore = d3.sum(rows.filter(r => r.target === ROOT), r => r.value);
const titlePositions = [0, 525, 1050];

const dom = new JSDOM("<!DOCTYPE html><body></body>");
const svg = d3.select(dom.window.document.body).append("svg")
  .attr("xmlns", "http://www.w3.org/2000/svg")
  .attr("width", width + 20).attr("height", height + verticalOffset + 10)
  .attr("viewBox", [-10, -verticalOffset, width + 20, height + verticalOffset + 10])
  .attr("style", `font-family: ${fontFamily};`);

const sankey = d3.sankey()
  .nodeId(d => d.id).nodeAlign(d3.sankeyRight).nodeWidth(25).nodePadding(20)
  .extent([[1, 5], [width - 1, height - 5]])
  .nodeSort((a, b) => {
    const oa = a.name.toLowerCase().includes("other"), ob = b.name.toLowerCase().includes("other");
    if (oa && !ob) return 1; if (!oa && ob) return -1; return b.value - a.value;
  });
const graph = sankey({ nodes: nodes.map(d => ({ ...d })), links: links.map(d => ({ ...d })) });
const color = d => labelColorMapping[d.name] || "rgb(156,158,159)";

// links as filled bands (robust in LibreOffice/Word, also for exactly horizontal links)
const band = d => {
  const x0 = d.source.x1, x1 = d.target.x0, xm = (x0 + x1) / 2, h = d.width / 2;
  return `M${x0},${d.y0 - h}C${xm},${d.y0 - h} ${xm},${d.y1 - h} ${x1},${d.y1 - h}`
    + `L${x1},${d.y1 + h}C${xm},${d.y1 + h} ${xm},${d.y0 + h} ${x0},${d.y0 + h}Z`;
};
const link = svg.append("g").attr("fill-opacity", 0.25)
  .selectAll("g").data(graph.links).join("g");
link.append("linearGradient")
  .attr("id", (d, i) => (d.uid = `link-${i}`))
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("x1", d => d.source.x1).attr("x2", d => d.target.x0)
  .call(g => g.append("stop").attr("offset", "0%").attr("stop-color", d => color(d.source)))
  .call(g => g.append("stop").attr("offset", "100%").attr("stop-color", d => color(d.target)));
link.append("path").attr("d", band).attr("fill", d => `url(#${d.uid})`);
// hatching ("//") as clipped line segments (SVG patterns are rendered black by LibreOffice/Word)
const defs = svg.append("defs");
let nClip = 0;
const hatch = (shapePath, [bx0, by0, bx1, by1], opacity) => {
  const id = `hatch-clip-${nClip++}`, h = by1 - by0, step = 12;
  defs.append("clipPath").attr("id", id).append("path").attr("d", shapePath);
  let d = "";
  for (let x = bx0 - h; x <= bx1; x += step) d += `M${x},${by1}L${x + h},${by0}`;
  svg.append("g").attr("clip-path", `url(#${id})`)
    .append("path").attr("d", d).attr("stroke", "#000").attr("stroke-width", 1.2).attr("stroke-opacity", opacity);
};
const rectPath = (x0, y0, x1, y1) => `M${x0},${y0}H${x1}V${y1}H${x0}Z`;
for (const d of graph.links.filter(d => d.eol))
  hatch(band(d), [d.source.x1, Math.min(d.y0, d.y1) - d.width / 2, d.target.x0, Math.max(d.y0, d.y1) + d.width / 2], 0.35);

svg.append("g").attr("stroke", "#000").attr("stroke-width", 2)
  .selectAll("rect").data(graph.nodes).join("rect")
  .attr("x", d => d.x0).attr("y", d => d.y0).attr("height", d => d.y1 - d.y0).attr("width", d => d.x1 - d.x0)
  .attr("fill", d => color(d));
// hatched node parts: end-of-life inflows of materials and the waste treatment node
for (const d of graph.links.filter(d => d.eol && d.source.name === "waste treatment"))
  hatch(rectPath(d.target.x0, d.y1 - d.width / 2, d.target.x1, d.y1 + d.width / 2),
        [d.target.x0, d.y1 - d.width / 2, d.target.x1, d.y1 + d.width / 2], 1);
for (const n of graph.nodes.filter(d => d.name === "waste treatment"))
  hatch(rectPath(n.x0, n.y0, n.x1, n.y1), [n.x0, n.y0, n.x1, n.y1], 1);

["emitting processes", "first tier materials", "grid components"].forEach((t, i) =>
  svg.append("text").attr("x", titlePositions[i]).attr("y", -verticalOffsetTitles).text(t)
    .style("font-size", fontsizeTitle).style("font-weight", "bold"));

const sub = s => s.replace("SF6", "SF₆").replace("CO2e", "CO₂e");
const labels = svg.append("g").selectAll("text").data(graph.nodes).join("text")
  .attr("x", d => d.x0 < width - 50 ? d.x1 + 8 : d.x0 - 8)
  .attr("y", d => (d.y1 + d.y0) / 2).attr("dy", "0.35em")
  .attr("text-anchor", d => d.x0 < width - 50 ? "start" : "end")
  .text(d => {
    if (d.name === ROOT) return d.name;
    const p = d.value / totalScore * 100;
    return `${sub(d.name)} (${p < 0.1 ? "<0.1" : p.toFixed(1)} %)`;
  })
  .style("font-size", fontsize).style("font-weight", d => d.name === ROOT ? "bold" : "normal");
labels.filter(d => d.name === ROOT).append("tspan")
  .attr("x", d => d.x0 - 8).attr("dy", "1.2em").attr("text-anchor", "end")
  .text(d => `${format(d.value)} Mt ${sub("CO2e")}`);

fs.writeFileSync(outPath, '<?xml version="1.0" encoding="UTF-8"?>\n' + svg.node().outerHTML.replaceAll("&nbsp;", "&#160;"));
console.log("nodes", graph.nodes.length, "total", totalScore.toFixed(2));
for (const n of graph.nodes) console.log(n.id, (n.value / totalScore * 100).toFixed(1));
