// Keep the handle input enabled so Flask still receives it in the GET request.
const lookupForm = document.querySelector(".lookup");
const submitButton = lookupForm.querySelector("button");
const buttonLabel = submitButton.querySelector(".button-label");

function setLoading(loading) {
    submitButton.disabled = loading;
    lookupForm.setAttribute("aria-busy", String(loading));
    buttonLabel.textContent = loading ? "Analysing…" : "Analyse profile";
}

lookupForm.addEventListener("submit", event => {
    if (submitButton.disabled) {
        event.preventDefault();
        return;
    }
    setLoading(true);
});

// A browser can restore the previous DOM when Back is pressed.
window.addEventListener("pageshow", () => setLoading(false));
