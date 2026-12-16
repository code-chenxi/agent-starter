(() => {
  function revealCurrentChapter() {
    const nav = document.querySelector('.offline-sidebar');
    const active = nav?.querySelector('[aria-current="page"]');
    if (!active || nav.scrollHeight <= nav.clientHeight + 1) return;
    const panel = nav.getBoundingClientRect();
    const item = active.getBoundingClientRect();
    if (item.top >= panel.top && item.bottom <= panel.bottom) return;
    nav.scrollTop += item.top - panel.top - (panel.height - item.height) / 2;
  }

  revealCurrentChapter();
  window.addEventListener('pageshow', revealCurrentChapter);

  const sidebar = document.querySelector('.offline-toc-sidebar');
  if (!sidebar) return;

  const sections = [...sidebar.querySelectorAll('.offline-page-toc a[href^="#"]')]
    .map(link => ({ link, heading: document.getElementById(link.getAttribute('href').slice(1)) }))
    .filter(({ heading }) => heading);
  if (!sections.length) return;

  let current = -1;
  let frame = 0;

  function update() {
    frame = 0;
    const readingLine = Math.min(120, window.innerHeight * 0.2);
    const page = document.scrollingElement;
    const scrollRange = page.scrollHeight - page.clientHeight;
    const atBottom = scrollRange > 2 && scrollRange - page.scrollTop <= 2;
    let next = -1;

    for (let i = 0; i < sections.length; i++) {
      const top = sections[i].heading.getBoundingClientRect().top;
      if (top <= readingLine || (atBottom && top < window.innerHeight)) next = i;
      else break;
    }
    if (current === next) return;
    current = next;

    sections.forEach(({ link }, index) => {
      link.classList.toggle('toc-passed', index < current);
      if (index === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });

    // Keep the active link in view without scrolling the document itself.
    if (current >= 0 && getComputedStyle(sidebar).position === 'sticky') {
      const active = sections[current].link.getBoundingClientRect();
      const panel = sidebar.getBoundingClientRect();
      if (active.bottom > panel.bottom) sidebar.scrollTop += active.bottom - panel.bottom;
      else if (active.top < panel.top) sidebar.scrollTop -= panel.top - active.top;
    }
  }

  function schedule() {
    if (!frame) frame = requestAnimationFrame(update);
  }

  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  window.addEventListener('hashchange', schedule);
  window.addEventListener('pageshow', schedule);
  schedule();
})();
