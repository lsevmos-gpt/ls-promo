(() => {
  const root = document.querySelector('[data-ls-schedule]');
  if (!root) return;
  const form = root.querySelector('form');
  const empty = root.querySelector('[data-ls-empty]');
  const expired = document.querySelector('[data-ls-expired]');
  const readDays = () => Array.from(root.querySelectorAll('[data-ls-day]')).map(day => ({
    day, slots: Array.from(day.querySelectorAll('.ls-slot'))
  }));
  let days = readDays();
  const activity = form.elements.namedItem('activity');
  const club = form.elements.namedItem('club');
  const params = new URL(window.location.href).searchParams;
  if (Array.from(activity.options).some(option => option.value === params.get('activity'))) activity.value = params.get('activity');
  if (Array.from(club.options).some(option => option.value === params.get('club'))) club.value = params.get('club');

  function filter() {
    const now = Date.now();
    const outdated = Date.parse(root.dataset.expires) <= now;
    root.hidden = outdated;
    expired.hidden = !outdated;
    if (outdated) return 0;
    let visible = 0;
    for (const { day, slots } of days) {
      let open = 0;
      for (const slot of slots) {
        const time = Date.parse(slot.querySelector('time').dateTime);
        const matches = (!activity.value || slot.dataset.activity === activity.value) &&
          (!club.value || slot.dataset.club === club.value) && time >= now;
        slot.hidden = !matches;
        if (matches) open++;
      }
      day.hidden = open === 0;
      visible += open;
    }
    empty.hidden = visible > 0;
    empty.textContent = visible > 0 ? '' : root.dataset.empty;
    return visible;
  }
  form.addEventListener('change', filter);
  form.hidden = false;
  if (filter() && typeof window.lsTrackPublicEvent === 'function') {
    window.lsTrackPublicEvent('fitness_schedule_view', {section:'schedule', club:club.value, activity:activity.value});
  }
  const caption = document.querySelector('p.ls-notice');
  let refreshing = false;

  async function refreshSchedule() {
    if (!caption || refreshing || document.hidden) return;
    refreshing = true;
    try {
      const response = await fetch('/fitness/raspisanie/', { cache: 'no-store' });
      if (!response.ok) return;
      const source = await response.text();
      if (!source.includes('<!-- fitness365-schedule:start -->')) return;

      const current = new DOMParser().parseFromString(source, 'text/html');
      const nextRoot = current.querySelector('[data-ls-schedule]');
      const nextCaption = current.querySelector('p.ls-notice');
      const nextActivity = nextRoot?.querySelector('select[name="activity"]');
      if (!nextCaption || !nextActivity || !Number.isFinite(Date.parse(nextRoot.dataset.expires))) return;
      if (nextCaption.textContent === caption.textContent && nextRoot.dataset.expires === root.dataset.expires) {
        filter();
        return;
      }

      const selectedActivity = activity.value;
      const fragment = document.createDocumentFragment();
      for (const day of nextRoot.querySelectorAll('[data-ls-day]')) {
        fragment.appendChild(document.importNode(day, true));
      }
      for (const entry of days) entry.day.remove();
      empty.after(fragment);
      days = readDays();

      activity.options.length = 0;
      for (const option of nextActivity.options) {
        activity.add(new Option(option.text, option.value));
      }
      activity.value = Array.from(activity.options).some(option => option.value === selectedActivity) ? selectedActivity : '';
      root.dataset.expires = nextRoot.dataset.expires;
      caption.textContent = nextCaption.textContent;
      filter();
    } catch {
      // Keep the last valid rendering when the page cannot be refreshed.
    } finally {
      refreshing = false;
    }
  }

  refreshSchedule();
  window.setInterval(refreshSchedule, 30 * 60 * 1000);
  document.addEventListener('visibilitychange', refreshSchedule);

})();
