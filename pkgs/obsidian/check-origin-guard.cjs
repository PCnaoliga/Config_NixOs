const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

// Testa o callback real extraido do aplicativo, sem iniciar Electron ou o cofre.
const source = fs.readFileSync(process.argv[2], "utf8");
const marker = 'f.onBeforeRequest({urls:[yt+"*/*"]},';
assert.equal(source.split(marker).length, 2, "O callback upstream mudou");
const start = source.indexOf(marker);
const end = source.indexOf("),f.onBeforeSendHeaders", start);
assert.ok(end > start, "Nao foi encontrado o fim do callback");

let listener;
vm.runInNewContext(source.slice(start, end + 1), {
  yt: "app://",
  he: "app://obsidian.md/",
  f: {
    onBeforeRequest(_filter, callback) {
      listener = callback;
    },
  },
});
assert.equal(typeof listener, "function");

function check(details, expectedCancel) {
  let calls = 0;
  listener(details, (response) => {
    calls++;
    assert.equal(response.cancel, expectedCancel);
  });
  assert.equal(calls, 1, "O callback deve responder exatamente uma vez");
}

const url = "app://obsidian.md/index.html";
check({ url }, true);
check({ url, frame: null }, true);
check({ url, frame: { origin: "app://obsidian.md" } }, false);
check({ url, frame: { origin: "https://example.com" } }, true);

const top = { origin: "null" };
top.top = top;
check({ url, frame: top }, false);
check({ url: "app://outro/index.html", frame: top }, true);
check({ url, frame: { origin: "null", top } }, true);

console.log("Obsidian: 7 testes do filtro de origem passaram.");
