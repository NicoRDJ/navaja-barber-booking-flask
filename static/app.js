const $ = (id) => document.getElementById(id);
const barbers = [...document.querySelectorAll('[data-barber]')].map((h) => ({ id: h.dataset.barber, name: h.dataset.name, count: h.querySelector('small') }));
const service = () => document.querySelector('[data-service][aria-pressed=true]').dataset;
const press = (group, on) => group.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === on)));
const nice = (iso, options) => new Date(`${iso}T12:00:00`).toLocaleDateString('en-US', options);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let day = document.body.dataset.today;
let choice = null;

/* Next open days: the shop is closed on Sundays. */
function drawDays() {
  const d = new Date(`${day}T12:00:00`);
  const list = [];
  while (list.length < 12) {
    if (d.getDay() !== 0) list.push(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`);
    d.setDate(d.getDate() + 1);
  }
  $('days').innerHTML = list.map((iso, i) => `<button type="button" data-day="${iso}" aria-pressed="${!i}"><small>${nice(iso, { weekday: 'short' })}</small><b>${nice(iso, { day: 'numeric' })}</b><small>${nice(iso, { month: 'short' })}</small></button>`).join('');
}

function clearChoice() {
  choice = null;
  $('ticket').classList.remove('show');
}

async function loadDay() {
  clearChoice();
  const response = await fetch(`/api/day?date=${day}`);
  const data = await response.json();
  $('grid').innerHTML = '';
  $('status').textContent = data.error || '';
  if (data.error) return;
  const need = Number(service().slots);
  const open = Object.fromEntries(barbers.map((b) => [b.id, 0]));
  data.slots.forEach((slot, i) => {
    const row = document.createElement('div');
    row.className = 'row';
    row.style.animationDelay = `${i * 18}ms`;
    row.innerHTML = `<time>${slot}</time>`;
    for (const barber of barbers) {
      const block = data.slots.slice(i, i + need);
      const free = block.length === need && block.every((s) => !data.busy[barber.id].includes(s));
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'slot';
      button.disabled = !free;
      button.textContent = free ? slot : '';
      button.setAttribute('aria-label', `${barber.name} ${slot} ${free ? 'free' : 'not available'}`);
      button.dataset.barber = barber.id;
      button.addEventListener('click', () => pick(barber, slot, button));
      if (free) open[barber.id] += 1;
      row.append(button);
    }
    $('grid').append(row);
  });
  barbers.forEach((b) => (b.count.textContent = `${open[b.id]} free`));
}

function pick(barber, slot, button) {
  choice = { barber: barber.id, start: slot, service: service().service, date: day, barberName: barber.name };
  document.querySelector('.pick')?.classList.remove('pick');
  button.classList.add('pick');
  $('t-title').textContent = `${service().name} with ${barber.name} · $${service().price}`;
  $('t-when').textContent = `${nice(day, { weekday: 'long', month: 'long', day: 'numeric' })} at ${slot}`;
  $('ticket').classList.add('show');
}

$('continue').addEventListener('click', () => {
  $('summary').textContent = `${$('t-title').textContent}. ${$('t-when').textContent}.`;
  $('error').textContent = '';
  $('form').hidden = false;
  $('done').hidden = true;
  $('confirm').showModal();
});

/* A calendar file made in the browser, so nothing else is sent anywhere. */
function calendar(booking, minutes) {
  const stamp = (d) => `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}T${String(d.getHours()).padStart(2, '0')}${String(d.getMinutes()).padStart(2, '0')}00`;
  const from = new Date(`${booking.date}T${booking.start}:00`);
  const to = new Date(from.getTime() + minutes * 60000);
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Navaja demo//EN', 'BEGIN:VEVENT', `UID:navaja-${booking.id}@example.invalid`, `DTSTAMP:${stamp(new Date())}`, `DTSTART:${stamp(from)}`, `DTEND:${stamp(to)}`, `SUMMARY:${booking.service} with ${booking.barber} at Navaja`, 'END:VEVENT', 'END:VCALENDAR'];
  return URL.createObjectURL(new Blob([lines.join('\r\n')], { type: 'text/calendar' }));
}

$('form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const { barberName, ...slot } = choice;
  const body = { ...slot, ...Object.fromEntries(new FormData(event.target)) };
  const response = await fetch('/api/bookings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) {
    $('error').textContent = data.error;
    if (response.status === 409) loadDay();
    return;
  }
  $('done-text').textContent = `${data.service} with ${data.barber}, ${nice(data.date, { weekday: 'long', month: 'long', day: 'numeric' })} at ${data.start}.`;
  $('ics').href = calendar(data, Number(service().slots) * 30);
  $('form').hidden = true;
  $('done').hidden = false;
  event.target.reset();
  loadDay();
});
$('cancel').addEventListener('click', () => $('confirm').close());
$('close').addEventListener('click', () => $('confirm').close());
$('days').addEventListener('click', (e) => {
  const button = e.target.closest('[data-day]');
  if (!button) return;
  press($('days'), button);
  day = button.dataset.day;
  loadDay();
});
document.querySelectorAll('[data-service]').forEach((b) => b.addEventListener('click', () => {
  press(b.parentElement, b);
  loadDay();
}));

/* The tools drift a little with the pointer. */
const art = document.querySelector('.hero img');
if (!still && matchMedia('(pointer: fine)').matches) {
  addEventListener('pointermove', (e) => (art.style.translate = `${(e.clientX / innerWidth - 0.5) * -22}px ${(e.clientY / innerHeight - 0.5) * -14}px`));
}
drawDays();
loadDay();
