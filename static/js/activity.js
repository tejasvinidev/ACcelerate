// Decorative activity pattern. The dashboard will use real submission counts.
const grid = document.querySelector(".activity");
const tiles = document.createDocumentFragment();
let seed = 101;
function randomLevel() {
    // Keep the same pattern on every visit.
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
}

for (let row = 0; row < 14; row++) {
    for (let col = 0; col < 60; col++) {
        const tile = document.createElement("i");
        const edge = (col - 29.5) / 30;
        const wave = 1.3 * Math.sin(col * 0.28) + 0.6 * Math.sin(col * 0.49);
        const depth = row - 7 + 9 * edge ** 2 + wave;
        const level = Math.floor(5 * randomLevel() ** 2);
        const brightness = [0.08, 0.17, 0.32, 0.62, 0.95][level];
        tile.style.opacity = brightness * Math.min(1, Math.max(0, depth / 7));
        if (level === 4) tile.className = "peak";
        tiles.append(tile);
    }
}
grid.append(tiles);
