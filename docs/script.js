/* ============================================================
   AIFoodBot — интерактивность лендинга
   Чистый JavaScript, без внешних зависимостей.
   ============================================================ */

/* Ссылка на Telegram-бота.
   ⚠️ Замените YOUR_BOT_USERNAME на username своего бота,
   например: "https://t.me/aifoodbot". */
const BOT_URL = "https://t.me/YOUR_BOT_USERNAME";

/* Небольшие помощники для выборки элементов */
const $ = (selector, scope = document) => scope.querySelector(selector);
const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));

/* Пользователь просит уменьшить анимацию — уважаем настройку */
const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- Кнопки «Открыть бота» ---------- */
function initBotLinks() {
  $$(".js-open-bot").forEach((link) => {
    link.setAttribute("href", BOT_URL);
    link.setAttribute("target", "_blank");
    link.setAttribute("rel", "noopener");
  });
}

/* ---------- Шапка: фон и тень при прокрутке ---------- */
function initNavbar() {
  const nav = $("#nav");
  if (!nav) return;

  let frameRequested = false;

  const update = () => {
    nav.classList.toggle("nav--scrolled", window.scrollY > 40);
    frameRequested = false;
  };

  // Слушатель пассивный, перерисовку планируем через requestAnimationFrame
  window.addEventListener(
    "scroll",
    () => {
      if (frameRequested) return;
      frameRequested = true;
      window.requestAnimationFrame(update);
    },
    { passive: true }
  );

  update();
}

/* ---------- Мобильное меню ---------- */
function initMobileMenu() {
  const burger = $("#burger");
  const links = $("#navLinks");
  if (!burger || !links) return;

  const mobileQuery = window.matchMedia("(max-width: 760px)");

  const setOpen = (open) => {
    const isOpen = Boolean(open);

    links.classList.toggle("nav__links--open", isOpen);
    burger.classList.toggle("nav__burger--open", isOpen);
    burger.setAttribute("aria-expanded", String(isOpen));
    burger.setAttribute("aria-label", isOpen ? "Закрыть меню" : "Открыть меню");

    // Блокируем прокрутку страницы под открытым меню
    document.body.classList.toggle("nav-open", isOpen);

    // Скрытые ссылки не должны получать фокус на мобильных
    if (mobileQuery.matches) {
      links.toggleAttribute("inert", !isOpen);
    } else {
      links.removeAttribute("inert");
    }
  };

  burger.addEventListener("click", () => {
    setOpen(!links.classList.contains("nav__links--open"));
  });

  // Клик по любой ссылке меню закрывает его
  links.addEventListener("click", (event) => {
    if (event.target.closest("a")) setOpen(false);
  });

  // Escape закрывает меню и возвращает фокус на бургер
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (!links.classList.contains("nav__links--open")) return;

    setOpen(false);
    burger.focus();
  });

  // Клик вне шапки закрывает меню
  document.addEventListener("click", (event) => {
    if (!links.classList.contains("nav__links--open")) return;
    if (!(event.target instanceof Element)) return;
    if (event.target.closest("#nav")) return;

    setOpen(false);
  });

  // При переходе на десктопную ширину меню больше не нужно
  const closeOnDesktop = () => {
    if (!mobileQuery.matches) setOpen(false);
  };

  if (typeof mobileQuery.addEventListener === "function") {
    mobileQuery.addEventListener("change", closeOnDesktop);
  } else if (typeof mobileQuery.addListener === "function") {
    // Запасной вариант для старых браузеров
    mobileQuery.addListener(closeOnDesktop);
  }

  // Начальное состояние: закрыто
  setOpen(false);
}

/* ---------- Появление секций при прокрутке ---------- */
function initReveal() {
  const items = $$(".reveal");
  if (!items.length) return;

  // Без IntersectionObserver или при reduced-motion показываем всё сразу
  if (!("IntersectionObserver" in window) || prefersReducedMotion) {
    items.forEach((item) => item.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;

        entry.target.classList.add("is-visible");
        obs.unobserve(entry.target); // анимация срабатывает один раз
      });
    },
    { threshold: 0.12 }
  );

  items.forEach((item) => observer.observe(item));
}

/* ---------- Анимация счётчиков в блоке статистики ---------- */
function initCounters() {
  const counters = $$(".stat__value[data-count]");
  if (!counters.length) return;

  const showFinalValue = (el) => {
    const target = Number.parseInt(el.dataset.count, 10);
    el.textContent = String(Number.isFinite(target) ? target : 0);
  };

  // При reduced-motion просто показываем итоговые числа
  if (prefersReducedMotion) {
    counters.forEach(showFinalValue);
    return;
  }

  // В HTML лежат реальные значения (на случай отключённого JS),
  // перед анимацией сбрасываем их к нулю.
  counters.forEach((el) => {
    el.textContent = "0";
  });

  const animateCounter = (el) => {
    if (el.dataset.counted === "true") return;
    el.dataset.counted = "true";

    const target = Number.parseInt(el.dataset.count, 10);

    // Ноль не анимируем — сразу оставляем корректное значение
    if (!Number.isFinite(target) || target <= 0) {
      el.textContent = "0";
      return;
    }

    const duration = 1200;
    const startTime = performance.now();

    // Плавное замедление к концу (easeOutCubic)
    const easeOut = (progress) => 1 - Math.pow(1 - progress, 3);

    const tick = (now) => {
      const progress = Math.min((now - startTime) / duration, 1);
      el.textContent = String(Math.round(easeOut(progress) * target));

      if (progress < 1) {
        window.requestAnimationFrame(tick);
      } else {
        el.textContent = String(target);
      }
    };

    window.requestAnimationFrame(tick);
  };

  if (!("IntersectionObserver" in window)) {
    counters.forEach(animateCounter);
    return;
  }

  const observer = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;

        animateCounter(entry.target);
        obs.unobserve(entry.target);
      });
    },
    { threshold: 0.4 }
  );

  counters.forEach((el) => observer.observe(el));
}

/* ---------- FAQ: одновременно открыт только один вопрос ---------- */
function initFaq() {
  const items = $$(".faq__item");
  if (items.length < 2) return;

  items.forEach((item) => {
    item.addEventListener("toggle", () => {
      if (!item.open) return;

      // Закрываем остальные открытые вопросы
      items.forEach((other) => {
        if (other !== item && other.open) other.open = false;
      });
    });
  });
}

/* ---------- Текущий год в футере ---------- */
function setCurrentYear() {
  const year = $("#year");
  if (year) year.textContent = String(new Date().getFullYear());
}

/* ---------- Запуск ---------- */
function init() {
  initBotLinks();
  initNavbar();
  initMobileMenu();
  initReveal();
  initCounters();
  initFaq();
  setCurrentYear();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
