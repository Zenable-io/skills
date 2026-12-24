/*
 * Tests for the repository-history charts' layout options.
 *
 * The report loads whichever ECharts version the app currently serves, and a
 * major version can move a default without raising an error, so any position the
 * layout depends on has to be stated by the template.
 */

const test = require("node:test");
const assert = require("node:assert/strict");

const { loadApp, minimalReport } = require("./harness");

/** Build one chart against a recording echarts and return the option it set. */
function optionSetBy(build) {
  const { api, document, sandbox } = loadApp(minimalReport());
  let option = null;
  document.querySelector = () => ({});
  document.body.classList.contains = (name) => name === "print-light-render";
  // app.js reads echarts as a bare global, which in the sandbox is not `window`.
  sandbox.echarts = {
    init: () => ({
      setOption: (value) => {
        option = value;
      },
    }),
  };
  build(api);
  return option;
}

const CHARTS = {
  "commits per year": (api) =>
    api.buildYearlyChart({
      commits_per_year: { 2025: 3 },
      merges_per_year: { 2025: 2 },
      pr_merges_per_year: { 2025: 1 },
    }),
  "commit size": (api) =>
    api.buildCommitSizeChart([
      { month: "2025-01", additions: 5, deletions: 2, mean_size: 7 },
    ]),
};

for (const [name, build] of Object.entries(CHARTS)) {
  test(`the ${name} legend sits in the space the grid reserves above the plot`, () => {
    const { legend, grid } = optionSetBy(build);
    assert.equal(legend.top, 0);
    assert.ok(grid.top > 0);
  });
}
