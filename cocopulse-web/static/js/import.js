/* Import screen: echo the chosen file, accept a drag-and-drop, and flag an
   unsupported extension before the upload round-trip. */
(function () {
  var drop = document.querySelector("[data-import-drop]");
  if (!drop) return;

  var input = drop.querySelector("[data-import-input]");
  var title = drop.querySelector("[data-import-title]");
  var note = drop.querySelector("[data-import-note]");
  var baseNote = note ? note.textContent : "";
  var allowed = [".csv", ".txt", ".tsv", ".xlsx", ".xlsm"];
  var idle = title ? title.textContent : "";

  function extension(name) {
    var dot = name.lastIndexOf(".");
    return dot === -1 ? "" : name.slice(dot).toLowerCase();
  }

  function show(file) {
    if (!file) {
      drop.classList.remove("is-set");
      if (title) title.textContent = idle;
      if (note) note.textContent = baseNote;
      return;
    }
    drop.classList.add("is-set");
    if (title) title.textContent = file.name;
    if (!note) return;
    var kb = file.size / 1024;
    var size = kb > 1024 ? (kb / 1024).toFixed(1) + " MB" : Math.max(1, Math.round(kb)) + " KB";
    note.textContent = allowed.indexOf(extension(file.name)) === -1
      ? "Unsupported file type — use .csv or .xlsx"
      : size + " · ready to import";
  }

  if (input) input.addEventListener("change", function () { show(input.files[0]); });

  ["dragenter", "dragover"].forEach(function (name) {
    drop.addEventListener(name, function (e) {
      e.preventDefault();
      drop.classList.add("is-drag");
    });
  });
  ["dragleave", "dragend", "drop"].forEach(function (name) {
    drop.addEventListener(name, function (e) {
      e.preventDefault();
      drop.classList.remove("is-drag");
    });
  });

  drop.addEventListener("drop", function (e) {
    var files = e.dataTransfer && e.dataTransfer.files;
    if (!files || !files.length || !input) return;
    try {
      var transfer = new DataTransfer();
      transfer.items.add(files[0]);
      input.files = transfer.files;
      show(files[0]);
    } catch (err) {
      // older browsers can't write to input.files — let the picker do it
      show(files[0]);
    }
  });
})();
