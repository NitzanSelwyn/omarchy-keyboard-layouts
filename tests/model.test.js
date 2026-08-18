const assert = require("node:assert/strict")
const Model = require("../KeyboardLayoutModel.js")

const briefs = Model.layoutBriefs("  brief: 'en'\n  description: English (US)\n")
assert.equal(Model.shortLabel("English (US)", briefs), "EN")
assert.equal(Model.shortLabel("Hebrew", { Hebrew: "he" }), "HE")
assert.equal(Model.isTypedKeyboard("power-button"), false)
assert.equal(Model.isTypedKeyboard("keychron-k2"), true)
assert.equal(Model.selectKeyboard([
  { name: "first", active_layout_index: 0 },
  { name: "second", active_layout_index: 1 }
], "").name, "second")

console.log("model.test.js: all checks passed")
