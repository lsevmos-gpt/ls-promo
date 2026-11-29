(() => {
  const form = document.querySelector('[data-ls-schedule] .ls-filters');
  const dialog = document.createElement('dialog');
  if (!form || typeof dialog.showModal !== 'function') return;

  const compact = matchMedia('(max-width: 740px), (hover: none) and (pointer: coarse)');
  let active = null;

  dialog.className = 'ls-picker-dialog';
  dialog.id = 'ls-schedule-picker';
  dialog.setAttribute('aria-labelledby', 'ls-picker-title');
  dialog.innerHTML = `
    <header class="ls-picker-header">
      <h2 id="ls-picker-title"></h2>
      <button type="button" class="ls-picker-close" aria-label="Закрыть">×</button>
    </header>
    <div class="ls-picker-options"></div>`;
  const title = dialog.querySelector('h2');
  const list = dialog.querySelector('.ls-picker-options');
  const close = dialog.querySelector('.ls-picker-close');
  document.body.append(dialog);

  function renderOptions() {
    const { select } = active;
    const focused = list.contains(document.activeElement) ? document.activeElement.value : null;
    const rows = Array.from(select.options, option => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'ls-picker-option';
      button.value = option.value;
      button.disabled = option.disabled;
      button.setAttribute('aria-pressed', String(option.selected));
      button.textContent = option.label;
      button.addEventListener('click', () => {
        select.value = option.value;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        dialog.close();
      });
      return button;
    });
    list.replaceChildren(...rows);
    return rows.find(row => row.value === (focused ?? select.value)) || close;
  }

  function open(control) {
    if (dialog.open) return;
    active = control;
    title.textContent = control.title;
    const selected = renderOptions();
    dialog.showModal();
    control.trigger.setAttribute('aria-expanded', 'true');
    selected.focus({ preventScroll: true });
    list.scrollTop = selected === close ? 0 : Math.max(0, selected.offsetTop - (list.clientHeight - selected.offsetHeight) / 2);
  }

  let touchOnBackdrop = false;
  dialog.addEventListener('pointerdown', event => { touchOnBackdrop = event.target === dialog; });
  dialog.addEventListener('click', event => {
    if (event.target === dialog && touchOnBackdrop) dialog.close();
  });
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    if (!active || dialog.open) return;
    active.trigger.setAttribute('aria-expanded', 'false');
    (compact.matches ? active.trigger : active.select).focus({ preventScroll: true });
    active = null;
  });
  compact.addEventListener('change', () => {
    if (!compact.matches && dialog.open) dialog.close();
  });

  for (const [name, label, prompt] of [
    ['club', 'Клуб', 'Выберите клуб'], ['activity', 'Занятие', 'Выберите занятие'],
  ]) {
    const select = form.elements.namedItem(name);
    if (!select) continue;
    const field = document.createElement('div');
    field.className = 'ls-picker-field';
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'ls-picker-trigger';
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.setAttribute('aria-controls', dialog.id);
    trigger.setAttribute('aria-expanded', 'false');
    const copy = document.createElement('span');
    const caption = document.createElement('span');
    caption.className = 'ls-picker-caption';
    caption.textContent = label;
    const value = document.createElement('span');
    value.className = 'ls-picker-value';
    copy.append(caption, value);
    trigger.append(copy);
    field.append(trigger);
    const nativeField = select.closest('label');
    nativeField.after(field);
    nativeField.classList.add('ls-picker-native');
    const control = { select, trigger, title: prompt };

    const sync = () => {
      const option = select.selectedOptions[0];
      value.textContent = option?.label || prompt;
    };
    sync();
    select.addEventListener('change', sync);
    new MutationObserver(() => {
      sync();
      if (dialog.open && active === control) renderOptions().focus({ preventScroll: true });
    }).observe(select, { childList: true });
    trigger.addEventListener('click', () => open(control));
  }
})();
