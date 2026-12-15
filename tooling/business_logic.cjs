/* Local, bounded adapter. No model calls, network, eval or artifact-selected modules. */
'use strict';
const fs = require('node:fs');
const Big = require('big.js');
const engine = require('@hbtgmbh/dmn-eval-js');
const parser = require('@hbtgmbh/dmn-eval-js/dist/feel');
require('loglevel').getLogger('dmn-eval-js').setLevel('silent');

class Unsupported extends Error {}
const deny = new Set(['__proto__', 'prototype', 'constructor']);
function safeNumber(x) {
  if (!Number.isFinite(x))
    throw new Unsupported('Non-finite number.');
  if (!new Big(x).eq(new Big(x.toPrecision(15))))
    throw new Unsupported('Numeric value exceeds the 15 significant digit bridge profile.');
}
function safeData(x) {
  if (typeof x === 'number') safeNumber(x);
  if (x && typeof x === 'object') for (const [k,v] of Object.entries(x)) {
    if (deny.has(k)) throw new Error('Reserved input name: ' + k);
    safeData(v);
  }
}
function parse(text, names, unary=false) {
  if (text.length > 4096) throw new Unsupported('Expression exceeds 4096 characters.');
  if (/\b(if|then|else|for|some|every|function|external|between|in)\b/.test(text.replace(/"(?:[^"\\]|\\.)*"/g, '')))
    throw new Unsupported('Expression uses constructs outside the simple profile.');
  const ast = parser.parse(text, { startRule: unary ? 'SimpleUnaryTests' : 'SimpleExpressions' });
  let count=0;
  function walk(n) {
    if (!n || typeof n !== 'object') return;
    if (++count > 512) throw new Unsupported('Expression exceeds 512 AST nodes.');
    if (Array.isArray(n)) { n.forEach(walk); return; }
    const allowed = new Set(['SimpleExpressions','ArithmeticExpression','ComparisonExpression',
      'QualifiedName','Name','Literal','SimpleUnaryTestsNode','SimplePositiveUnaryTest',
      'Interval','IntervalStartLiteral','IntervalEndLiteral']);
    if (!allowed.has(n.type)) throw new Unsupported('Unsupported expression node: ' + n.type);
    if (n.type === 'ArithmeticExpression' && !['+','-','*','/'].includes(n.operator))
      throw new Unsupported('Unsupported arithmetic operator: ' + n.operator);
    if (n.type === 'ComparisonExpression' && !['=','!=','<','<=','>','>='].includes(n.operator))
      throw new Unsupported('Unsupported comparison operator: ' + n.operator);
    if (n.type === 'QualifiedName') {
      if (unary) throw new Unsupported('This table profile supports constant unary tests only.');
      if (n.names.length !== 1) throw new Unsupported('Qualified paths are outside the scalar profile.');
      const name=n.names[0].nameChars;
      if (deny.has(name) || !names.includes(name)) throw new Error('Undeclared input: ' + name);
    }
    if (n.type === 'Literal' && typeof n.value === 'number') {
      safeNumber(n.value);
      const literal=text.slice(n.loc.start.offset,n.loc.end.offset).trim();
      if (!new Big(literal).eq(n.value)) throw new Unsupported('Numeric literal loses precision at the engine boundary.');
    }
    if (n.type === 'SimpleExpressions' && n.simpleExpressions.length !== 1)
      throw new Unsupported('Exactly one scalar expression is supported.');
    for (const [k,v] of Object.entries(n)) if (!['loc','type','value'].includes(k) && v && typeof v === 'object') walk(v);
  }
  walk(ast); return ast;
}
function comparable(a, b, operator) {
  if (['=', '!='].includes(operator)) {
    if (a !== null && b !== null && typeof a !== typeof b)
      throw new Unsupported('Cross-type equality is outside this profile.');
  } else if (typeof a !== 'number' || typeof b !== 'number') {
    throw new Unsupported('Ordered comparisons require numeric operands in this profile.');
  }
}
function checkEvaluation(n, context, input) {
  if (!n || typeof n !== 'object') return;
  if (Array.isArray(n)) { n.forEach(x=>checkEvaluation(x,context,input)); return; }
  for (const [k,v] of Object.entries(n)) if (k !== 'loc') checkEvaluation(v,context,input);
  const evaluate = child => child.build({context});
  if (n.type === 'ComparisonExpression')
    comparable(evaluate(n.expr_1), evaluate(n.expr_2), n.operator);
  if (n.type === 'SimplePositiveUnaryTest')
    comparable(input, evaluate(n.operand), n.operator || '=');
  if (n.type === 'Interval') {
    comparable(input, evaluate(n.startpoint), '<');
    comparable(input, evaluate(n.endpoint), '<');
  }
  if (n.type !== 'ArithmeticExpression') return;
  const value = child => {
    const v=child === null ? 0 : child.build({context});
    if (typeof v !== 'number') throw new Unsupported('Arithmetic with null/non-number operands is outside this profile.');
    safeNumber(v); return v;
  };
  const a=value(n.operand_1), b=value(n.operand_2);
  if (n.operator === '/' && b === 0) throw new Unsupported('Division by zero needs an explicit supported rule.');
  const exact = new Big(a)[{'+':'plus','-':'minus','*':'times','/':'div'}[n.operator]](b);
  if (n.operator === '/' && !exact.times(b).eq(a)) throw new Unsupported('Non-terminating division/rounding is outside this profile.');
  const actual=n.build({context});
  safeNumber(actual);
  if (!exact.eq(new Big(actual))) throw new Unsupported('Numeric precision would be lost by the engine bridge.');
}
function expression(ast, context) {
  checkEvaluation(ast, context);
  const value=ast.build({...context,isBuiltInFn:true})[0];
  if (value === undefined) throw new Error('Expression returned an undefined result.');
  safeData(value); return value;
}
async function main(request) {
  const names=request.names;
  const expressions=(request.expressions || []).map(x=>parse(x.text,names,x.unary));
  if (request.mode === 'feel') return { values: request.cases.map(context=>{
    safeData(context); return expression(expressions[0], context);
  }) };
  const decisions=await engine.decisionTable.parseDmnXml(request.xml);
  // The XML/profile checks in Python restrict execution to one table, scalar input
  // names and constant output entries. No dependency recursion or user functions.
  const table=decisions[request.decision_id].decisionTable;
  const values=[], hits=[];
  for (const context of request.cases) {
    safeData(context);
    const matched=[];
    for (let i=0;i<table.rules.length;i++) {
      const rule=table.rules[i];
      const matches=rule.input.map((ast,j)=>{
        checkEvaluation(ast,context,context[table.inputExpressions[j]]);
        return ast.build(context)(context[table.inputExpressions[j]]);
      });
      if (matches.some(v=>typeof v !== 'boolean')) throw new Unsupported('Unary test has an unknown/non-boolean outcome.');
      if (matches.every(Boolean)) matched.push(i);
    }
    if (table.hitPolicy === 'UNIQUE' && matched.length > 1) throw new Error('UNIQUE hit policy has overlapping rules.');
    if (!matched.length) { values.push(null); hits.push([]); continue; }
    const result=engine.decisionTable.evaluateDecision(request.decision_id,decisions,{...context,isBuiltInFn:true});
    safeData(result); values.push(result); hits.push(matched);
  }
  return {values,hits};
}
(async()=>{
  if (process.argv[2] === '--identity') {
    process.stdout.write(JSON.stringify({node:process.version,files:Object.keys(require.cache).sort()}));
    return;
  }
  try { const result=await main(JSON.parse(fs.readFileSync(0,'utf8'))); process.stdout.write(JSON.stringify({status:'pass',...result})); }
  catch(e) { process.stdout.write(JSON.stringify({status:e instanceof Unsupported?'incomplete':'error',message:e.message})); }
})();
