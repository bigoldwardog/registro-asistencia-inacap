(() => {
    const slides = [...document.querySelectorAll('.login-slide')];
    const controls = document.querySelector('.login-background-controls');
    const toggle = document.querySelector('.login-background-toggle');
    const dots = [...document.querySelectorAll('.login-background-dots span')];
    if (slides.length < 2 || !controls || !toggle) return;

    let current = 0;
    let paused = false;
    let timer = null;

    function advance() {
        // Si una fotografía aún no cargó, conservar la actual sin mostrar un hueco.
        let next = current;
        for (let offset = 1; offset < slides.length; offset++) {
            const candidate = (current + offset) % slides.length;
            if (slides[candidate].complete && slides[candidate].naturalWidth > 0) {
                next = candidate;
                break;
            }
        }
        if (next === current) return;
        slides.forEach(slide => slide.classList.remove('is-leaving'));
        slides[current].classList.remove('is-active');
        slides[current].classList.add('is-leaving');
        slides[next].classList.add('is-active');
        dots.forEach((dot, i) => dot.classList.toggle('is-current', i === next));
        current = next;
    }

    function update() {
        window.clearInterval(timer);
        timer = null;
        controls.hidden = false;
        toggle.textContent = paused ? 'Reanudar fondo' : 'Pausar fondo';
        if (!paused && !document.hidden) {
            timer = window.setInterval(advance, 7000);
        }
    }
    toggle.addEventListener('click', () => { paused = !paused; update(); });
    document.addEventListener('visibilitychange', update);
    update();
})();
