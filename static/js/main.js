document.addEventListener('DOMContentLoaded', () => {
  // Menu mobile
  const ham = document.getElementById('hamburger');
  const topNav = document.querySelector('.vb-top');
  ham && ham.addEventListener('click', () => {
    topNav.classList.toggle('open');
  });

  // ScrollReveal
  if(window.ScrollReveal){
    const sr = ScrollReveal({ distance: '30px', duration: 700, easing: 'ease-out', origin: 'bottom', reset: false });
    sr.reveal('.reveal', { interval: 120 });
    sr.reveal('.reveal.delay-1', { delay: 150 });
    sr.reveal('.reveal.delay-2', { delay: 300 });
    sr.reveal('.carousel-item', { interval: 120 });
  }
});
