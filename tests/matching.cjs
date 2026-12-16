const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ctx = {};
vm.runInNewContext(fs.readFileSync('src/inventree_kicad_library_importer/templates/inventree_kicad_library_importer/matching.html','utf8'), ctx);
const {evaluateRules, mappedRow} = ctx;
const symbol = {name:'LED red',fields:{Reference:'D',Color:'red',Empty:'',M:'Maker',N:'1/2'}};
function profile(priority,conditions,mode='ALL') {
    return {name:'test',configuration:{rules:{enabled:true,priority,conditions,mode}}};
}
const diode = profile(1,[['Reference','Equals','d']]);
const led = profile(2,[['Symbol name','Starts with','LED'],['Color','Ends with','ed'],
    ['Empty','Property exists',''],['Color','Property has a value',''],['Color','Contains','E'],
    ['Color','Does not equal','green'],['Color','Does not contain','black'],['Color','Does not start with','g']]);
assert.equal(evaluateRules(symbol,[diode,led]).profile,led);
assert.equal(evaluateRules(symbol,[led,led]).status,'Conflict');
assert.equal(evaluateRules(symbol,[profile(1,[['Missing','Does not equal','x']])]).status,'Unmatched');
assert.equal(evaluateRules(symbol,[profile(1,[['Empty','Property has a value',''],['Color','Equals','RED']],'ANY')]).status,'Matched');
assert.equal(evaluateRules({...symbol,error:'bad'},[led]).status,'Excluded');
const config = {manufacturer:'M',mpn:'N',description:'',category:'LED',mappings:[['Color','Colour'],['Empty','Skip']]};
const data = {categories:[[1,'LED']],templates:[[1,'','Colour'],[2,'','Skip']]};
assert.equal(JSON.stringify(mappedRow(symbol,config,3,data).parameters),'{"1":"red"}');
assert.equal(mappedRow(symbol,config,3,data).category,3);
assert.throws(()=>mappedRow(symbol,config,null,{...data,templates:[]}));
console.log('Matching and row mapping passed');
// Run the documented example through the real parser and browser matching logic.
const {execFileSync} = require('node:child_process');
const rows = JSON.parse(execFileSync('python', ['-c', `
import json, sys
from pathlib import Path
sys.path.insert(0, 'src')
from inventree_kicad_library_importer.symbols import scan
print(json.dumps(scan(Path('examples/example_library.kicad_sym').read_text(encoding='utf8'))))
`], {encoding: 'utf8'}));
const bundle = JSON.parse(fs.readFileSync('examples/example_profiles.json', 'utf8'));
assert.equal(bundle.name, 'Example passives');
const catalogue = {
    categories: [[1, 'Capacitors'], [2, 'Resistors']],
    templates: [[1, '', 'Rated voltage']],
};
const actual = rows.map(row => {
    const match = evaluateRules(row, bundle.profiles);
    if (!match.profile) return [row.name, match.status];
    const mapped = mappedRow(row, match.profile.configuration, null, catalogue);
    return [row.name, mapped.category, mapped.manufacturer, mapped.mpn, mapped.parameters[1]];
});
assert.deepEqual(actual, [
    ['Capacitor base', 'Unmatched'],
    ['C-100n', 1, 'Example Components', 'C100N-25V/R', '25 V'],
    ['C-220n', 1, 'Example Components', 'C220N-16V', '16 V'],
    ['R-10k', 2, 'Example Components', 'R10K-1%', undefined],
    ['C-blocked', 1, 'Unknown Example', 'CHECK-ME', undefined],
    ['Connection', 'Excluded'],
]);
console.log('Documented library and profile set passed');

const workshop=JSON.parse(fs.readFileSync('examples/workshop.json','utf8'));
const unseen={name:'Never classified before', fields:{Reference:'C', MPN:'X', Description:'ceramic'}};
assert.equal(evaluateRules(unseen,workshop.profiles).status,'Matched');
assert.equal(evaluateRules({...unseen,name:'EXAMPLE-C'},workshop.profiles).status,'Excluded');
assert.equal(evaluateRules({...unseen,fields:{...unseen.fields,MPN:''}},workshop.profiles).status,'Unmatched');
assert.equal(evaluateRules({...unseen,fields:{Reference:'C',MPN:'X',Footprint:'A:SmallCap'}},workshop.profiles).status,'Matched');
assert.equal(evaluateRules(unseen,[...workshop.profiles,workshop.profiles[0]]).status,'Conflict');
console.log('Nested rules, unseen names, empty fields, exclusions and ties passed');

const workshopRows=JSON.parse(execFileSync('python',['-c',`
import sys,json
from pathlib import Path
sys.path.insert(0,'src')
from inventree_kicad_library_importer.symbols import scan
print(json.dumps(scan(Path('examples/workshop.kicad_sym').read_text(encoding='utf8'))))
`]));
assert.equal(workshopRows.length,9);
assert.ok(workshopRows.find(r=>r.name==='New ceramic').inherited.includes('Footprint'));
assert.deepEqual(workshopRows.map(r=>evaluateRules(r,workshop.profiles).status),
    ['Unmatched','Matched','Matched','Matched','Excluded','Matched','Matched','Matched','Excluded']);
