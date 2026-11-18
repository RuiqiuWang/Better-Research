const board = root.querySelector('.br-board');
const layer = board.querySelector('svg g');
const nodes = Array.from(board.querySelectorAll('button')).sort((a,b) => a.dataset.node - b.dataset.node);
const details = Array.from(root.querySelectorAll('.br-reader article'));
let selected = 0;
function draw() {
  const bounds = board.getBoundingClientRect();
  layer.replaceChildren();
  for (const [a,b,label] of edges) {
    const from = nodes[a].getBoundingClientRect();
    const to = nodes[b].getBoundingClientRect();
    const x = from.right - bounds.left, y = from.top + from.height / 2 - bounds.top;
    const u = to.left - bounds.left - 3, v = to.top + to.height / 2 - bounds.top;
    const mid = (x+u)/2;
    const fromColumn = nodes[a].parentElement;
    const toColumn = nodes[b].parentElement;
    const adjacent = fromColumn.nextElementSibling === toColumn;
    const shortForward = u > x && adjacent;
    const path = document.createElementNS('http://www.w3.org/2000/svg','path');
    // Forward links run between columns. Feedback links use the space above the cards.
    const end = to.left - bounds.left + to.width / 2;
    const top = to.top - bounds.top - 4;
    const route = 23;
    path.setAttribute('d', shortForward
      ? `M ${x} ${y} C ${mid} ${y} ${mid} ${v} ${u} ${v}`
      : `M ${x} ${y} L ${x+12} ${y} L ${x+12} ${route} H ${end} V ${top}`);
    path.setAttribute('marker-end', `url(#${root.id}-arrow)`);
    path.style.strokeWidth = a===selected || b===selected ? 2.5 : 1.3;
    layer.append(path);
    const text = document.createElementNS('http://www.w3.org/2000/svg','text');
    text.setAttribute('x', shortForward ? mid : (x+end)/2);
    text.setAttribute('y', shortForward ? (y+v)/2-7 : route-4);
    text.setAttribute('text-anchor','middle');
    text.textContent = Array.from(label).length > 8 ? Array.from(label).slice(0,7).join('')+'…' : label;
    layer.append(text);
  }
}
function select(i) {
  selected = i;
  for (const [j,node] of nodes.entries()) {
    node.setAttribute('aria-pressed', String(i===j));
    details[j].hidden = i!==j;
  }
  draw();
}
nodes.forEach((node,i) => node.addEventListener('click', () => select(i)));
select(0);
new ResizeObserver(draw).observe(board);
