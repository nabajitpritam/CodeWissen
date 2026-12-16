// Small DOM double for report state and event logic. No layout assertions.
const fs = require('node:fs'),
  vm = require('node:vm'),
  assert = require('node:assert/strict');
const html = fs.readFileSync('wissen-report/index.html', 'utf8');
class Element {
  constructor() {
    this.children = [];
    this.style = {};
    this.value = '';
    this.textContent = '';
  }
  append(x) {
    this.children.push(x);
    x.parentNode = this;
  }
  replaceChildren() {
    this.children = [];
  }
  setAttribute() {}
  get text() {
    return this.textContent + this.children.map(x => x.text).join(' ');
  }
  click(s) {
    this.children.find(x => x.text.startsWith(s)).onclick();
  }
}
const nodes = {},
  document = {
    getElementById: id => nodes[id] ??= new Element(),
    createElement: () => new Element(),
    createElementNS: () => new Element(),
    addEventListener() {}
  };
document.getElementById('data').textContent = html.split('id="data">')[1].split('</script>')[0];
new Element().append(document.getElementById('view'));
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0], {
  document
});
const {
  files,
  tabs,
  view,
  detail,
  search
} = nodes;
files.click('currency');
tabs.click('Impact');
assert.match(view.text, /api → checkout → (ledger|pricing) → currency/);
tabs.click('Findings');
view.click('BOUNDARY');
assert.match(detail.text, /discounts.py/);
tabs.click('Calls');
assert.match(view.text, /pricing.total/);
tabs.click('Coupling');
assert.match(view.text, /checkout/);
tabs.click('Snapshot');
assert.match(view.text, /discounts → pricing/);
search.value = 'reserve';
search.oninput();
assert.equal(files.children.length, 1);
console.log('UI logic passed');
