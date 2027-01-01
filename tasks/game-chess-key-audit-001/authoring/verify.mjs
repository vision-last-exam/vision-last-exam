// A second enumeration using chessops, independent of the Python move generator.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
import { Chess } from 'chessops/chess';
import { parseFen } from 'chessops/fen';
import { makeUci } from 'chessops/util';

const load = path => JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
const positions = load('../solution/positions.json');
const correct = load('../tests/gt.json');

function* moves(state) {
  for (const [from, squares] of state.allDests()) {
    for (const to of squares) {
      if (state.board.pawn.has(from) && (to < 8 || to >= 56)) {
        for (const promotion of ['rook','knight','bishop','queen']) yield {from,to,promotion};
      } else yield {from,to};
    }
  }
}

function play(state,m) {
  const next = state.clone();
  next.play(m);
  return next;
}

// White seeks one winning move. Black seeks one refutation.
// A terminal position wins for White only if Black is checkmated.
function forced(state,depth) {
  if (!depth) return state.turn==='black' && state.isCheckmate();
  const white = state.turn === 'white';
  let moved = false;
  for(const move of moves(state)) {
    moved = true;
    if (forced(play(state,move),depth-1)===white) return white;
  }
  if (!moved) return !white && state.isCheck();
  return !white;
}

let pieces=0, alternatives=0;
const sum = Array(6).fill(0);
for(const [n,[fen,tag]] of Object.entries(positions)) {
  const state = Chess.fromSetup(parseFen(fen+' w - - 0 1').unwrap()).unwrap();
  pieces += state.board.occupied.size();
  const options = Array.from(moves(state));
  const solutions = options.filter(m=>forced(play(state,m),4));
  alternatives += options.length-1;
  assert(solutions.some(m=>makeUci(m)===correct[n][0]));
  const key = solutions.find(m=>makeUci(m)===correct[n][0]);
  const after = play(state,key);
  const row = [makeUci(key),0,0,0,0,0,0];
  for(const reply of moves(after)) {
    row[1]++;
    const middle = play(after,reply);
    let wins = 0;
    for(const second of moves(middle)) {
      const branch = play(middle,second);
      row[2]++;
      if (branch.isCheck()) row[3]++;
      if (branch.isCheckmate()) row[4]++;
      if (forced(branch,2)) wins++;
    }
    assert(wins>0);
    row[5]+=wins;
    if(wins>=2) row[6]++;
  }
  assert.deepEqual(row,correct[n]);
  for(let i=0;i<6;i++) sum[i]+=row[i+1];
  console.log(n,tag,solutions.map(makeUci).join(' '),options.length);
}
console.log({pieces,alternatives,sum});
