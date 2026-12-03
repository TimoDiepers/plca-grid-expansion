// Fig. 3 Sankey: port of https://observablehq.com/@timo-diepers-ws/sankey-grid-status-quo-de
// usage: npm install && npm run build   (writes figs/Fig3_sankey.svg from data/results/sankey_data.csv)
import fs from "fs";
import { JSDOM } from "jsdom";
import * as d3base from "d3";
import * as d3s from "d3-sankey";
const d3 = { ...d3base, ...d3s };
const [csvPath, outPath] = process.argv.slice(2);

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
  "end-of-life": colors.bordeaux75, "waste treatment": colors.bordeaux50,   // new in revision (as in Fig. 4)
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

const link = svg.append("g").attr("fill", "none").attr("stroke-opacity", 0.25)
  .selectAll("g").data(graph.links).join("g");
link.append("linearGradient")
  .attr("id", (d, i) => (d.uid = `link-${i}`))
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("x1", d => d.source.x1).attr("x2", d => d.target.x0)
  .call(g => g.append("stop").attr("offset", "0%").attr("stop-color", d => color(d.source)))
  .call(g => g.append("stop").attr("offset", "100%").attr("stop-color", d => color(d.target)));
// exactly horizontal links have a zero-height bounding box, which some renderers (LibreOffice, Word)
// skip when stroked with a gradient: shift their end by 1 px
const linkPath = d => d3.sankeyLinkHorizontal()({ ...d, y1: Math.abs(d.y0 - d.y1) < 1 ? d.y1 + 1 : d.y1 });
link.append("path").attr("d", linkPath)
  .attr("stroke", d => `url(#${d.uid})`).attr("stroke-width", d => Math.max(1, d.width));

svg.append("g").attr("stroke", "#000").attr("stroke-width", 2)
  .selectAll("rect").data(graph.nodes).join("rect")
  .attr("x", d => d.x0).attr("y", d => d.y0).attr("height", d => d.y1 - d.y0).attr("width", d => d.x1 - d.x0)
  .attr("fill", d => color(d));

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
