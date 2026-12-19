// Read the percentages calculated by Jinja after the dashboard has rendered.
for (const bar of document.querySelectorAll("[data-height]")) {
    bar.style.height = bar.dataset.height + "%";
}

// Jinja serializes the two datasets once. Changing the selected date needs no API call.
const data = JSON.parse(document.getElementById("chart-data").textContent);

function drawProgression(history) {
    const panel = document.getElementById("progression");
    const chart = panel.querySelector("svg");
    const slider = panel.querySelector("input");
    const ratings = history.map(round => round.new_rating);
    const bottom = Math.floor(Math.min(...ratings) / 100) * 100;
    const step = Math.max(25, Math.ceil((Math.max(...ratings) - bottom) / 100) * 25);
    const x = i => ratings.length === 1 ? 280 : 56 + i * 440 / (ratings.length - 1);
    const y = rating => 198 - (rating - bottom) * 44 / step;

    function draw(tag, attrs) {
        const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
        for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
        chart.append(node);
        return node;
    }

    for (let i = 0; i <= 4; i++) {
        const rating = bottom + step * i;
        draw("line", { x1: 50, x2: 510, y1: y(rating), y2: y(rating) });
        draw("text", { x: 42, y: y(rating) + 5, "text-anchor": "end" }).textContent = rating;
    }
    draw("polyline", { points: ratings.map((r, i) => x(i) + "," + y(r)).join(" ") });
    if (history.length <= 24) {
        ratings.forEach((r, i) => draw("circle", { cx: x(i), cy: y(r), r: 4 }));
    }
    const marker = draw("circle", { r: 8, class: "selected" });
    function select(i) {
        const round = history[i];
        slider.value = i;
        marker.setAttribute("cx", x(i));
        marker.setAttribute("cy", y(round.new_rating));
        const change = (round.change > 0 ? "+" : "") + round.change;
        const label = round.date + " · " + round.new_rating + " (" + change + ") · " + round.contest_name;
        panel.querySelector("output").textContent = label;
        slider.setAttribute("aria-valuetext", label);
    }
    slider.addEventListener("input", () => select(slider.valueAsNumber));
    chart.addEventListener("click", event => {
        const bounds = chart.getBoundingClientRect();
        const position = (event.clientX - bounds.left) * 520 / bounds.width;
        const index = Math.round((position - 56) / 440 * (ratings.length - 1));
        select(Math.max(0, Math.min(ratings.length - 1, index)));
    });
    select(history.length - 1);
    panel.hidden = false;
}

function drawCalendar(counts) {
    const grid = document.getElementById("calendar");
    if (!grid) return;
    // Match analytics.py. Use UTC arithmetic on the Kolkata calendar date.
    const today = new Intl.DateTimeFormat("sv-SE", {
        timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit"
    }).format(new Date());
    const day = new Date(today + "T00:00:00Z");
    day.setUTCDate(day.getUTCDate() - 27);

    for (let i = 0; i < 7; i++) {
        const heading = document.createElement("span");
        heading.textContent = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][(day.getUTCDay() + i) % 7];
        grid.append(heading);
    }
    const output = document.getElementById("day");
    for (let i = 0; i < 28; i++) {
        const date = day.toISOString().slice(0, 10);
        const count = counts[date] || 0;
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = count;
        button.dataset.level = [1, 4, 7, 10].filter(min => count >= min).length;
        const label = date + " · " + count + (count === 1 ? " submission" : " submissions");
        button.setAttribute("aria-label", label);
        function inspect() {
            grid.querySelector("[aria-pressed=true]")?.setAttribute("aria-pressed", "false");
            button.setAttribute("aria-pressed", "true");
            output.textContent = label;
        }
        button.setAttribute("aria-pressed", "false");
        button.addEventListener("click", inspect);
        grid.append(button);
        if (i === 27) inspect();
        day.setUTCDate(day.getUTCDate() + 1);
    }
}

if (data.history.length) drawProgression(data.history);
drawCalendar(data.activity);
document.querySelector('a[href="#topics"]').addEventListener("click", () => {
    document.getElementById("topics").open = true;
});
