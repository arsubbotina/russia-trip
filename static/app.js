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

function updateOriginOptions() {
  const select = byId("origin-place");
  const places = cities.find((city) => city.name === citySelect.value)?.start_places || [];
  select.replaceChildren(new Option("Выбрать отправную точку", ""),
    ...places.map((place) => new Option(place.name, String(place.id))));
}

function updateDayFields() {
  const count = Math.min(14, Number(form.elements.days.value) || 1);
  const fields = byId("day-windows");
  byId("day-override").hidden = count < 2;
  while (fields.children.length > count) fields.lastElementChild.remove();
  for (let index = fields.children.length; index < count; index += 1) {
    const row = elem("fieldset", "fields day-window-fields");
    row.append(elem("legend", "", "День " + (index + 1)));
    for (const [part, title] of [["start", "С"], ["end", "До"]]) {
      const label = elem("label", "field", title);
      const input = elem("input");
      input.type = "time";
      input.dataset.part = part;
      label.append(input);
      row.append(label);
    }
    fields.append(row);
  }
}

const mapScripts = new Map();

function loadMapScript(url, integrity) {
  if (!mapScripts.has(url)) {
    const promise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = url;
      if (integrity) {
        script.integrity = integrity;
        script.crossOrigin = "anonymous";
      }
      script.onload = resolve;
      script.onerror = () => {
        script.remove();
        reject(new Error("Карта недоступна."));
      };
      document.head.append(script);
    }).catch((error) => {
      mapScripts.delete(url);
      throw error;
    });
    mapScripts.set(url, promise);
  }
  return mapScripts.get(url);
}

function renderMap(day, activeMaps) {
  const details = elem("details", "day-map-panel");
  const status = elem("p", "route-note");
  status.setAttribute("role", "status");
  const mapNode = elem("div", "day-map");
  mapNode.hidden = true;
  mapNode.setAttribute("aria-label", "Карта маршрута дня " + day.number);
  details.append(elem("summary", "", "Показать маршрут на карте"), status, mapNode);
  let requested = false;
  let map;
  details.addEventListener("toggle", async () => {
    if (!details.open) return;
    if (map) {
      map.invalidateSize?.();
      return;
    }
    if (requested) return;
    requested = true;
    status.textContent = "Прокладываем путь по улицам…";
    try {
      const data = await api("/api/map-route", day.map_route);
      if (!data.lines.length) throw new Error("Сервис не вернул линию маршрута. Открой маршрут дня в 2ГИС.");
      const points = day.map_route.points;
      if (data.provider === "2gis") {
        await loadMapScript("https://mapgl.2gis.com/api/js/v1");
        if (!details.isConnected) return;
        mapNode.hidden = false;
        map = new mapgl.Map(mapNode, {key: data.map_key, center: points[0], zoom: 13});
        for (const coordinates of data.lines) new mapgl.Polyline(map, {coordinates, width: 5, color: "#21694c"});
        for (const coordinates of points) new mapgl.Marker(map, {coordinates});
        const lng = points.map((point) => point[0]);
        const lat = points.map((point) => point[1]);
        map.fitBounds({southWest: [Math.min(...lng), Math.min(...lat)], northEast: [Math.max(...lng), Math.max(...lat)]});
        activeMaps.push(() => map.destroy());
      } else {
        await loadMapScript("https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js",
          "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=");
        if (!details.isConnected) return;
        mapNode.hidden = false;
        map = L.map(mapNode, {scrollWheelZoom: false});
        L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
          attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
          maxZoom: 19,
        }).addTo(map);
        const line = L.polyline(data.lines.map((segment) => segment.map(([lon, lat]) => [lat, lon])),
          {color: "#21694c", weight: 5}).addTo(map);
        points.forEach(([lon, lat], index) => {
          L.circleMarker([lat, lon], {radius: 6, color: "#21694c", fillColor: "#fff", fillOpacity: 1})
            .bindTooltip(String(index + 1)).addTo(map);
        });
        map.fitBounds(line.getBounds(), {padding: [22, 22], maxZoom: 17});
        activeMaps.push(() => map.remove());
      }
      status.textContent = data.provider === "2gis" ? "Путь по улицам · 2ГИС" : "Путь по улицам · OSRM";
      map.invalidateSize?.();
    } catch (error) {
      mapNode.hidden = true;
      if (map) {
        if (typeof map.destroy === "function") map.destroy();
        else map.remove();
        map = undefined;
      }
      status.textContent = "Не удалось показать путь на карте. Открой маршрут дня в 2ГИС.";
      requested = false;
    }
  });
  return details;
}

const activeMaps = [];

function setAIAvailability(configured) {
  useAI.disabled = !configured;
  useAI.checked = configured;
  byId("ai-note").textContent = configured
    ? "ИИ выбирает места и порядок посещения с учётом погоды, времени на осмотр и дорогу."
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
  info.append(elem("h4", "", step.kind === "origin" && step.name !== "Старт по координатам" ? "Старт · " + step.name : step.name));
  const price = step.kind !== "sight" ? "" : step.free ? "бесплатно"
    : step.price == null ? "билет · цена на сайте места" : "билет ≈ " + step.price.toLocaleString("ru-RU") + " ₽";
  const meta = elem("p", "step-meta");
  for (const label of [step.category, step.minutes ? duration(step.minutes) : "", price].filter(Boolean)) {
    meta.append(elem("span", "", label));
  }
  if (meta.childElementCount) info.append(meta);
  if (step.description) info.append(elem("p", "", step.description));
  if (step.reason) info.append(elem("p", "reason", "Подбор ИИ. " + step.reason));
  const links = elem("div", "step-links");
  if (step.map) links.append(externalLink("Найти место в 2ГИС ↗", step.map));
  if (step.website) links.append(externalLink(step.kind === "sight" ? "Официальный сайт ↗" : "Сайт места ↗", step.website));
  info.append(links);
  item.append(elem("time", "step-time", step.start + (step.minutes ? "–" + step.end : "")), info);
  return item;
}

function formatTemperature(value) {
  return (value > 0 ? "+" : "") + value + " °C";
}

function weatherLine(day) {
  if (!day.weather) return "На часы прогулки прогноз недоступен.";
  const {min_temperature, max_temperature, conditions, indoor_reason} = day.weather;
  const temperature = min_temperature === max_temperature ? formatTemperature(min_temperature)
    : [min_temperature, max_temperature].map(formatTemperature).join(" … ");
  const forecast = "На время прогулки · " + temperature + " · " + conditions.join(", ");
  return indoor_reason ? forecast + ". Подобраны места в помещении." : forecast;
}

function renderResult(route) {
  const result = byId("result");
  byId("result-title").textContent = route.title || route.city + (route.mode === "layover" ? " · пересадка" : " · маршрут по городу");
  const source = { ai: "Порядок посещения составил ИИ", mixed: "Часть маршрута составил ИИ", algorithm: "Маршрут по каталогу", catalog: "Готовый маршрут из каталога" };
  byId("result-source").textContent = source[route.source];
  const content = byId("route-content");
  activeMaps.splice(0).forEach((destroy) => destroy());
  content.replaceChildren();
  const metrics = elem("dl", "metrics");
  if (route.layover) {
    appendMetric(metrics, "Вся пересадка", duration(route.layover.total));
    appendMetric(metrics, "Время в городе", duration(route.layover.free_minutes));
  } else {
    appendMetric(metrics, "Дней в маршруте", route.days.length + " " + plural(route.days.length, ["день", "дня", "дней"]));
    appendMetric(metrics, "Программа с переходами", duration(route.minutes));
  }
  const ticketTotal = route.days.length && (route.tickets_total || !route.unknown_ticket_prices)
    ? "≈ " + route.tickets_total.toLocaleString("ru-RU") + " ₽" : "—";
  appendMetric(metrics, route.people > 1 ? "Билеты для группы" : "Билеты на одного", ticketTotal);
  if (route.current_weather) {
    const weather = route.current_weather;
    appendMetric(metrics, "Погода сейчас · " + weather.time, formatTemperature(weather.temperature) + " · " + weather.condition);
  }
  content.append(metrics);
  if (route.layover) content.append(layoverDetails(route.layover));
  if (route.message) content.append(elem("p", "route-message empty-message", route.message));
  if (route.ai_message) content.append(elem("p", "route-message empty-message", route.ai_message));
  if (route.unknown_ticket_prices) {
    content.append(elem("p", "route-note", "В сумму входят только билеты с проверенной ценой. Остальные цены смотри на сайтах мест."));
  }
  if (route.price_message) content.append(elem("p", "route-note", route.price_message));
  if (route.days.length) {
    const stack = elem("div", "day-stack");
    for (const day of route.days) {
      const container = elem("article", "day");
      const heading = elem("header", "day-head");
      heading.append(
        elem("h3", "", route.layover ? "Прогулка во время пересадки" : "День " + day.number + (day.date ? " · " + day.date.slice(5).split("-").reverse().join(".") : "")),
        elem("span", "", duration(day.minutes)),
      );
      const steps = elem("ol", "step-list");
      day.steps.forEach((step) => steps.append(renderStep(step)));
      container.append(heading);
      if (day.window) container.append(elem("p", "route-note", "Доступное время: " + day.window.join("–")));
      if (day.date) container.append(elem("p", "route-note", weatherLine(day)));
      if (day.requested_meals) {
        const description = "Приёмы пищи: " + day.meals + " из " + day.requested_meals;
        container.append(elem("p", "route-note", description));
      }
      if (day.map_route) container.append(renderMap(day, activeMaps));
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
    content.append(elem("p", "route-note", "Цены билетов сверены с сайтами мест. Сумма рассчитана на указанное число участников. Еда, транспорт и дополнительные услуги оплачиваются отдельно."));
  }
  if (route.weather_source && (route.forecast_available || route.current_weather)) {
    const credit = elem("p", "route-note", "Данные о погоде · ");
    credit.append(externalLink("Open-Meteo", route.weather_source), document.createTextNode(" · "),
      externalLink("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"));
    content.append(credit);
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

citySelect.addEventListener("change", () => {
  updateOriginOptions();
  byId("origin-address").value = "";
});
byId("origin-place").addEventListener("change", () => {
  if (byId("origin-place").value) byId("origin-address").value = "";
});
byId("origin-address").addEventListener("input", () => {
  if (byId("origin-address").value) byId("origin-place").value = "";
});
form.elements.days.addEventListener("input", updateDayFields);
updateDayFields();

form.addEventListener("invalid", (event) => {
  const details = event.target.closest("details");
  if (details) details.open = true;
}, true);
form.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  if (Number(data.days) > 1) {
    data.day_windows = Array.from(byId("day-windows").children, (row) =>
      Object.fromEntries(Array.from(row.querySelectorAll("input"), (input) => [input.dataset.part, input.value])));
  }
  data.use_ai = useAI.checked && !useAI.disabled;
  data.prefs = [...selectedInterests, data.prefs.trim()].filter(Boolean).join(", ");
  submitRoute(data);
});

api("/api/catalog").then((data) => {
  cities = data.cities;
  const previous = citySelect.value;
  citySelect.replaceChildren(...cities.map((city) => new Option(city.name, city.name)));
  if (cities.some((city) => city.name === previous)) citySelect.value = previous;
  updateOriginOptions();
  if (data.geocoder_configured) {
    byId("origin-label").textContent = "Или адрес / координаты";
    byId("origin-address").placeholder = "Улица и номер дома";
  }
  renderPopular(data.popular);
  setAIAvailability(data.ai_configured);
}).catch((error) => {
  showError("catalog-error", error.message);
  showError("plan-error", error.message);
  setAIAvailability(false);
});
