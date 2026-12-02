/* Public marketing pages. Connect after initializing the approved site counter.
   Mark actions with data-ls-goal. The club's web counter is 99482953.
   Do not include on account, login or payment pages. */
(() => {
  if (window.lsPublicEventsBound) return;
  window.lsPublicEventsBound = true;
  const goals = new Set(['club_select','tap_phone','route_click','fitness_schedule_view',
    'fitness_class_select','pass_select','store_click','massage_contact']);
  const values = {
    club: ['heroes','konnoi','kuibysheva'],
    section: ['home','club','cards','fitness','trainer','massage','promo','app','bar','schedule','fitboxing'],
    store: ['app_store','google_play','rustore'],
    product: ['graphite','green','impulse22','fitness8','fitness12','fitness16','single','trainer'],
    channel: ['phone','messenger'],
    placement: ['navigation','hero','catalog','footer','card'],
    activity: ['pilates','yoga','stretching','aerostretching','tabata','barre','healthy_back',
      'functional','fit_mix','lady_dance','jumping','womens_health']
  };
  function track(goal, params = {}) {
    if (!goals.has(goal) || typeof window.ym !== 'function') return;
    const safe = {};
    for (const [key, options] of Object.entries(values)) {
      if (options.includes(params[key])) safe[key] = params[key];
    }
    window.ym(99482953, 'reachGoal', goal, safe);
  }
  window.lsTrackPublicEvent = track;
  const clubPhones = {'+79780225050':'heroes','+79782363636':'konnoi','+79788040777':'kuibysheva'};
  document.addEventListener('click', (event) => {
    const el = event.target instanceof Element && event.target.closest('[data-ls-goal], .membership [data-open-app]');
    if (!el) return;
    const params = {};
    for (const key of Object.keys(values)) params[key] = el.getAttribute('data-ls-' + key);
    let name = el.getAttribute('data-ls-goal');
    if (!name) {
      const membership = el.closest('.membership');
      params.product = document.querySelector('[data-plan-mode="impulse22"][aria-pressed="true"]') ? 'impulse22' :
        values.product.find(product => membership.classList.contains(product));
      if (!params.product) return;
      name = 'pass_select';
      params.section = location.pathname === '/cards/' ? 'cards' : 'club';
    }
    if (name === 'club_select' && el.getAttribute('role') === 'tab' && el.getAttribute('aria-selected') === 'true') return;
    if (name === 'tap_phone' && el.id === 'club-phone') params.club = clubPhones[el.getAttribute('href')?.slice(4)];
    if (name === 'club_select' && el instanceof HTMLAnchorElement && /^\/clubs\//.test(el.pathname)) {
      params.club = el.pathname.split('/')[2];
    }
    track(name, params);
  }, {capture:true});
})();
