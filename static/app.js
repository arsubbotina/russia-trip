"use strict";

const byId = (id) => document.getElementById(id);
const form = byId("plan-form");
const citySelect = byId("city");
const useAI = byId("use-ai");
const planButton = byId("plan-button");
const selectedInterests = new Set();
const images = {
  1: [
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/85/Saint_Basil%27s_Cathedral_and_the_Red_Square.jpg/960px-Saint_Basil%27s_Cathedral_and_the_Red_Square.jpg",
    "Собор Василия Блаженного и Красная площадь",
  ],
  2: [
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/83/Saint_Isaac%27s_Cathedral_in_SPB.jpeg/960px-Saint_Isaac%27s_Cathedral_in_SPB.jpeg",
    "Исаакиевский собор",
  ],
  3: [
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/de/Kul_Sharif_Mosque%2C_Kazan_%2846957847842%29.jpg/960px-Kul_Sharif_Mosque%2C_Kazan_%2846957847842%29.jpg",
    "Мечеть Кул-Шариф в Казани",
  ],
};

let cities = [];
let busy = false;

function elem(tag, className = "", content = "") {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = content;
  return element;
}

function control(label, className, action) {
  const button = elem("button", className, label);
  button.type = "button";
  button.addEventListener("click", action);
  return button;
}

function externalLink(label, url) {
  const link = elem("a", "", label);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function showError(id, message = "") {
  const target = byId(id);
  target.textContent = message;
  target.hidden = !message;
}

async function api(path, body) {
  const options = { headers: { Accept: "application/json" } };
  if (body !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Сайт не смог связаться с сервером. Проверь подключение и повтори.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "Запрос не удался. Попробуй ещё раз.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function setAIAvailability(configured) {
  useAI.disabled = !configured;
  useAI.checked = configured;
  byId("ai-note").textContent = configured
    ? "ИИ выбирает места и порядок посещения с учётом времени на осмотр и дорогу."
    : "ИИ пока не подключён. Маршрут можно построить по каталогу.";
}

function plural(number, forms) {
  const remainder = number % 100;
  if (remainder >= 11 && remainder <= 14) return forms[2];
  return { 1: forms[0], 2: forms[1], 3: forms[1], 4: forms[1] }[number % 10] || forms[2];
}

function duration(minutes) {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return [hours ? hours + " ч" : "", rest || !hours ? rest + " мин" : ""].filter(Boolean).join(" ");
}

function appendMetric(list, label, value) {
  const metric = elem("div", "metric");
  metric.append(elem("dt", "", label), elem("dd", "", value));
  list.append(metric);
}

function layoverDetails(info) {
  const block = elem("div", "airline");
  const heading = info.from || info.to
    ? [info.from, "пересадка", info.to].filter(Boolean).join(" → ")
    : "Расчёт пересадки";
  block.append(
    elem("h3", "", heading),
    elem("p", "", info.arrival + " · прилёт в аэропорт «" + info.airport_in + "». " + info.departure + " · вылет из аэропорта «" + info.airport_out + "»."),
    elem("p", "", info.arrival_buffer + " мин на выход, " + info.to_city + " мин в город, " + info.to_airport + " мин в аэропорт и " + info.reserve + " мин запаса перед вылетом."),
  );
  if (info.leave_city) {
    block.append(elem("p", "", "Из города нужно выехать к " + info.leave_city + ". Плановое прибытие в аэропорт в " + info.arrive_airport + "."));
  }
  return block;
}

function renderStep(step) {
  const item = elem("li", "step " + step.kind);
  if (step.leg) {
    const { leg } = step;
    const transition = elem("div", "leg");
    const timeLabel = (leg.source === "estimate" ? "Около " : "") + duration(leg.minutes) + " " + leg.mode;
    transition.append(elem("span", "leg-time", timeLabel));
    if (leg.meters !== null) {
      const distance = leg.meters < 1000
        ? leg.meters.toLocaleString("ru-RU") + " м"
        : (leg.meters / 1000).toLocaleString("ru-RU", { maximumFractionDigits: 2 }) + " км";
      transition.append(elem("span", "", distance + " по маршруту"));
    }
    transition.append(externalLink("Маршрут до места в 2ГИС ↗", leg.map));
    if (leg.instructions?.length) {
      const details = elem("details");
      const directions = elem("ol");
      for (const instruction of leg.instructions) directions.append(elem("li", "", instruction));
      details.append(elem("summary", "", "Как пройти или проехать · 2ГИС"), directions);
      transition.append(details);
    }
    item.append(transition);
  }
  const info = elem("div", "step-info");
  info.append(elem("h4", "", step.name));
  const price = step.free ? "бесплатно" : (step.price ? "≈ " + step.price.toLocaleString("ru-RU") + " ₽" : "");
  const meta = elem("p", "step-meta");
  for (const label of [step.category, duration(step.minutes), price].filter(Boolean)) {
    meta.append(elem("span", "", label));
  }
  info.append(meta);
  if (step.description) info.append(elem("p", "", step.description));
  if (step.reason) info.append(elem("p", "reason", "Подбор ИИ. " + step.reason));
  const links = elem("div", "step-links");
  links.append(externalLink("Найти место в 2ГИС ↗", step.map));
  if (step.website) links.append(externalLink("Сайт места ↗", step.website));
  info.append(links);
  item.append(elem("time", "step-time", step.start + "–" + step.end), info);
  return item;
}

function renderResult(route) {
  const result = byId("result");
  byId("result-title").textContent = route.title || route.city + (route.mode === "layover" ? " · пересадка" : " · маршрут по городу");
  const source = { ai: "Порядок посещения составил ИИ", algorithm: "Маршрут по каталогу", catalog: "Готовый маршрут из каталога" };
  byId("result-source").textContent = source[route.source];
  const content = byId("route-content");
  content.replaceChildren();
  const metrics = elem("dl", "metrics");
  if (route.layover) {
    appendMetric(metrics, "Вся пересадка", duration(route.layover.total));
    appendMetric(metrics, "Время в городе", duration(route.layover.free_minutes));
  } else {
    appendMetric(metrics, "Дней в маршруте", route.days.length + " " + plural(route.days.length, ["день", "дня", "дней"]));
    appendMetric(metrics, "Программа с переходами", duration(route.minutes));
  }
  appendMetric(metrics, route.people > 1 ? "Билеты для всей группы" : "Билеты на одного", route.days.length ? "≈ " + route.tickets_total.toLocaleString("ru-RU") + " ₽" : "—");
  content.append(metrics);
  if (route.layover) content.append(layoverDetails(route.layover));
  if (route.message) content.append(elem("p", "route-message empty-message", route.message));
  if (route.ai_message) content.append(elem("p", "route-message empty-message", route.ai_message));
  if (route.days.length) {
    const stack = elem("div", "day-stack");
    for (const day of route.days) {
      const container = elem("article", "day");
      const heading = elem("header", "day-head");
      heading.append(
        elem("h3", "", route.layover ? "Прогулка во время пересадки" : "День " + day.number),
        elem("span", "", duration(day.minutes)),
      );
      const steps = elem("ol", "step-list");
      day.steps.forEach((step) => steps.append(renderStep(step)));
      container.append(heading);
      if (day.window) container.append(elem("p", "route-note", "Доступное время: " + day.window.join("–")));
      if (day.map) container.append(externalLink("Открыть маршрут дня в 2ГИС ↗", day.map));
      container.append(steps);
      stack.append(container);
    }
    content.append(stack);
    const providers = new Set(route.days.flatMap((day) => day.steps.map((step) => step.leg?.source)));
    if (providers.has("2gis")) {
      content.append(elem("p", "route-note", "Расстояния и время в пути рассчитывает 2ГИС."));
    }
    if (providers.has("osm")) {
      const credit = elem("p", "route-note", "Маршрутизация OSRM, данные ");
      credit.append(
        externalLink("© OpenStreetMap", "https://www.openstreetmap.org/copyright"),
        document.createTextNode(". "),
        externalLink("Исправить карту", "https://www.openstreetmap.org/fixthemap"),
      );
      content.append(credit);
    }
    if (providers.has("estimate")) {
      content.append(elem("p", "route-note", "Пометка «Около» означает оценку времени. Открой переход в 2ГИС, чтобы сверить путь."));
    }
    content.append(elem("p", "route-note", "Перед поездкой сверь время в пути, входы, часы работы и цены. Еда и транспорт в стоимость билетов не входят."));
  }
  result.hidden = false;
  result.focus({ preventScroll: true });
  result.scrollIntoView();
}

function arrow() {
  const icon = elem("span", "", "→");
  icon.setAttribute("aria-hidden", "true");
  return icon;
}

function setBusy(next) {
  busy = next;
  planButton.disabled = next;
  planButton.replaceChildren(
    document.createTextNode(next ? "Составляем маршрут…" : "Построить маршрут"),
    arrow(),
  );
}

async function submitRoute(data) {
  if (busy) return;
  showError("plan-error");
  setBusy(true);
  try {
    renderResult(await api("/api/plan", data));
  } catch (error) {
    showError("plan-error", error.message);
  } finally {
    setBusy(false);
  }
}

function renderPopular(routes) {
  const list = byId("popular-list");
  list.replaceChildren();
  for (const city of cities) {
    const card = elem("article", "city-card");
    const picture = elem("img");
    [picture.src, picture.alt] = images[city.id];
    picture.loading = "lazy";
    const content = elem("div", "city-card-content");
    const links = elem("ul");
    for (const route of routes.filter((entry) => entry.city === city.name)) {
      const row = elem("li");
      row.append(control(route.title, "card-link", async () => {
        showError("catalog-error");
        try {
          renderResult(await api("/api/popular/" + route.route_id));
        } catch (error) {
          showError("catalog-error", error.message);
        }
      }));
      links.append(row);
    }
    content.append(elem("h3", "", city.name), links);
    card.append(picture, content);
    list.append(card);
  }
}

document.querySelectorAll("[data-interest]").forEach((button) => button.addEventListener("click", () => {
  const interest = button.dataset.interest;
  if (selectedInterests.has(interest)) selectedInterests.delete(interest);
  else selectedInterests.add(interest);
  button.setAttribute("aria-pressed", String(selectedInterests.has(interest)));
}));

form.addEventListener("invalid", (event) => {
  const details = event.target.closest("details");
  if (details) details.open = true;
}, true);
form.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  data.use_ai = useAI.checked && !useAI.disabled;
  data.prefs = [...selectedInterests, data.prefs.trim()].filter(Boolean).join(", ");
  submitRoute(data);
});

api("/api/catalog").then((data) => {
  cities = data.cities;
  const previous = citySelect.value;
  citySelect.replaceChildren(...cities.map((city) => new Option(city.name, city.name)));
  if (cities.some((city) => city.name === previous)) citySelect.value = previous;
  renderPopular(data.popular);
  setAIAvailability(data.ai_configured);
}).catch((error) => {
  showError("catalog-error", error.message);
  showError("plan-error", error.message);
  setAIAvailability(false);
});
