// Drafts belong to one set of detections. Never use a frame number as a persistent ID.
function setupPersonReports(dialog, stop, serverNow, notify) {
  const form = dialog.querySelector('form');
  const person = form.querySelector('#report-person');
  const stamp = form.querySelector('#report-frame');
  const fields = form.querySelector('fieldset');
  const download = form.querySelector('#report-download');
  const rows = [...fields.querySelectorAll('[data-field]')].map(row => ({
    key: row.dataset.field, input: row.querySelector('input'), source: row.querySelector('select')
  }));
  const drafts = new Map();
  let frame = null;
  let selected = '';

  function readFields() {
    const values = {};
    for (const {key, input, source} of rows) {
      const value = input.value.trim();
      values[key] = {value: value || null, source: value ? source.value : 'unknown'};
    }
    return values;
  }

  function updateSources() {
    for (const {input, source} of rows) {
      source.required = Boolean(input.value.trim());
      source.disabled = !source.required;
      if (!source.required) source.value = '';
    }
  }

  function selectPerson() {
    if (selected) drafts.set(selected, readFields());
    selected = person.value;
    fields.disabled = download.disabled = !selected;
    const values = drafts.get(selected);
    for (const {key, input, source} of rows) {
      input.value = values?.[key].value || '';
      source.value = values?.[key].source || '';
    }
    updateSources();
  }

  function clear() {
    frame = null;
    selected = '';
    drafts.clear();
    form.reset();
    person.replaceChildren();
    stamp.textContent = '';
    fields.disabled = download.disabled = true;
  }

  function open(source, data) {
    if (!data.updated_at_ms || Math.abs(serverNow() - data.updated_at_ms) > 3000) {
      notify('Wait for a fresh detection');
      return;
    }
    stop();
    clear();
    // Subsequent live polls update the button, never this snapshot.
    frame = {
      camera: source, result_time: new Date(data.updated_at_ms).toISOString(),
      width: data.frame_width, height: data.frame_height,
      people: data.detections.map(box => ({...box, nearby_bags: [...box.nearby_bags]}))
    };
    stamp.textContent = `${source.toUpperCase()} · ${frame.result_time} · Frozen results`;
    if (frame.people.length > 1) person.add(new Option('Choose a person', ''));
    for (const box of frame.people) {
      person.add(new Option(`P${box.number} · ${box.position} · ${box.upper_color} / ${box.lower_color}`, String(box.number)));
    }
    selectPerson();
    dialog.showModal();
  }

  person.addEventListener('change', selectPerson);
  fields.addEventListener('input', updateSources);
  form.addEventListener('submit', event => {
    event.preventDefault();
    updateSources();
    if (!frame || !selected || !form.reportValidity()) return;
    const {people, ...reference} = frame;
    const report = {
      ...reference,
      exported_at: new Date().toISOString(),
      camera_estimates: people.find(box => String(box.number) === selected),
      reported_demographics: readFields()
    };
    const file = new Blob([JSON.stringify(report, null, 2)], {type: 'application/json'});
    const link = document.createElement('a');
    link.href = URL.createObjectURL(file);
    link.download = `${frame.camera}-${Date.parse(frame.result_time)}-P${selected}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });
  dialog.querySelector('#report-stop').addEventListener('click', stop);
  dialog.querySelector('#report-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', clear);
  window.addEventListener('pagehide', () => {
    if (dialog.open) dialog.close();
    clear();
  });

  return function updateReportButton(source, data) {
    const button = document.querySelector(`[data-report="${source}"]`);
    button.hidden = !(data.enabled && data.available && data.detections?.length);
    button.onclick = button.hidden ? null : () => open(source, data);
  };
}
