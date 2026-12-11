import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const dictionaries = ["en", "ru", "lv"].map(locale =>
  JSON.parse(readFileSync(new URL("../src/locales/" + locale + ".json", import.meta.url), "utf8"))
);
const expected = Object.keys(dictionaries[0]).sort();
for (const dict of dictionaries) {
  assert.deepEqual(Object.keys(dict).sort(), expected);
  for (const key of expected) assert.ok(typeof dict[key] === "string" && dict[key].trim(), key);
}
console.log("EN/RU/LV dictionaries have matching non-empty keys");
