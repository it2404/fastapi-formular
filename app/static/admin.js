(function () {
  "use strict";

  const container = document.getElementById("questions");
  const addBtn = document.getElementById("add-question");
  const form = document.getElementById("survey-form");
  const hidden = document.getElementById("questions_json");
  if (!container || !addBtn || !form || !hidden) return;

  const TEMPLATE = `
    <div class="qe-head">
      <span class="qe-index"></span>
      <button type="button" class="btn btn-sm btn-danger qe-remove">Odebrat</button>
    </div>
    <div class="field">
      <label>Text otázky</label>
      <input type="text" class="qe-text" maxlength="500" placeholder="Např. Jak jsi spokojený?">
    </div>
    <div class="field-row">
      <div class="field">
        <label>Typ odpovědi</label>
        <select class="qe-type">
          <option value="text">Volný text</option>
          <option value="single">Jedna odpověď</option>
          <option value="multiple">Více odpovědí</option>
        </select>
      </div>
      <div class="field">
        <label class="inline-check"><input type="checkbox" class="qe-required" checked> Povinná</label>
      </div>
    </div>
    <div class="field qe-options-field" hidden>
      <label>Možnosti (jedna na řádek)</label>
      <textarea class="qe-options" rows="4" placeholder="Ano&#10;Ne&#10;Nevím"></textarea>
    </div>
  `;

  function toggleOptions(block) {
    const type = block.querySelector(".qe-type").value;
    const field = block.querySelector(".qe-options-field");
    field.hidden = type === "text";
  }

  function makeQuestion(data) {
    const block = document.createElement("div");
    block.className = "question-editor";
    block.innerHTML = TEMPLATE;

    block.querySelector(".qe-text").value = data.text || "";
    block.querySelector(".qe-type").value = data.qtype || "text";
    block.querySelector(".qe-required").checked = data.required !== false;
    block.querySelector(".qe-options").value = (data.options || []).join("\n");

    block.querySelector(".qe-type").addEventListener("change", function () {
      toggleOptions(block);
    });
    block.querySelector(".qe-remove").addEventListener("click", function () {
      block.remove();
      renumber();
    });

    toggleOptions(block);
    container.appendChild(block);
    renumber();
  }

  function renumber() {
    const blocks = container.querySelectorAll(".question-editor");
    blocks.forEach(function (block, index) {
      block.querySelector(".qe-index").textContent = "Otázka " + (index + 1);
    });
  }

  function serialize() {
    return Array.from(container.querySelectorAll(".question-editor"))
      .map(function (block) {
        return {
          text: block.querySelector(".qe-text").value.trim(),
          qtype: block.querySelector(".qe-type").value,
          required: block.querySelector(".qe-required").checked,
          options: block
            .querySelector(".qe-options")
            .value.split("\n")
            .map(function (s) {
              return s.trim();
            })
            .filter(Boolean),
        };
      })
      .filter(function (q) {
        return q.text.length > 0;
      });
  }

  addBtn.addEventListener("click", function () {
    makeQuestion({});
  });

  form.addEventListener("submit", function () {
    hidden.value = JSON.stringify(serialize());
  });

  let initial = [];
  try {
    initial = JSON.parse(hidden.value || "[]");
  } catch (err) {
    initial = [];
  }
  if (!Array.isArray(initial) || initial.length === 0) initial = [{}];
  initial.forEach(makeQuestion);
})();
