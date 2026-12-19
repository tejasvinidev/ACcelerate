// SQLite stores problem tags as a JSON array.
for (const cell of document.querySelectorAll("[data-tags]")) {
    try {
        const tags = JSON.parse(cell.dataset.tags);
        cell.textContent = tags.join(", ") || "—";
    } catch {
        cell.textContent = "—";
    }
}

const filters = document.querySelector("#filters");
const saved = document.querySelectorAll("#saved .item");
if (saved.length) {
    filters.hidden = false;
    filters.addEventListener("click", event => {
        const choice = event.target.closest("button");
        if (!choice) return;
        for (const button of filters.querySelectorAll("button")) {
            button.setAttribute("aria-pressed", button === choice);
        }
        const status = choice.dataset.filter;
        let visible = 0;
        for (const row of saved) {
            row.hidden = Boolean(status && row.dataset.status !== status);
            if (!row.hidden) visible++;
        }
        const empty = document.querySelector("#empty");
        empty.hidden = visible > 0;
        empty.textContent = status === "Solved" ? "No solved problems yet." : "No problems left to do.";
    });
}

// The Flask route returns up to 30 matches per search.
const matches = document.querySelectorAll("#matches .item");
const size = 5;
let start = 0;
function showPage() {
    const end = Math.min(start + size, matches.length);
    matches.forEach((row, index) => row.hidden = index < start || index >= end);
    const extra = matches.length === 30 ? " · Refine your search for more" : "";
    document.querySelector("#count").textContent =
        "Showing " + (start + 1) + "–" + end + " of " + matches.length + extra;
    document.querySelector("#prev").disabled = start === 0;
    document.querySelector("#next").disabled = end === matches.length;
}
if (matches.length) {
    document.querySelector("#pages").hidden = matches.length <= size;
    document.querySelector("#prev").onclick = () => { start -= size; showPage(); };
    document.querySelector("#next").onclick = () => { start += size; showPage(); };
    showPage();
}
