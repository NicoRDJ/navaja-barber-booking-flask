const $ = (id) => document.getElementById(id);
const barbers = [...document.querySelectorAll('[data-barber]')].map((h) => ({ id: h.dataset.barber, name: h.textContent }));
const service = () => document.querySelector('[data-service][aria-pressed=true]');
let choice = null;

async function loadDay() {
  const response = await fetch(`/api/day?date=${$('date').value}`);
  const data = await response.json();
  $('grid').innerHTML = '';
  $('status').textContent = data.error || '';
  if (data.error) return;
  const need = Number(service().dataset.slots);
  data.slots.forEach((slot, i) => {
    const row = document.createElement('div');
    row.className = 'row';
    row.style.animationDelay = `${i * 22}ms`;
    row.innerHTML = `<time>${slot}</time>`;
    for (const barber of barbers) {
      const block = data.slots.slice(i, i + need);
      const free = block.length === need && block.every((s) => !data.busy[barber.id].includes(s));
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'slot';
      button.disabled = !free;
      button.textContent = free ? 'Free' : '';
      button.setAttribute('aria-label', `${barber.name} ${slot} ${free ? 'free' : 'not available'}`);
      button.dataset.barber = barber.id;
      button.addEventListener('click', () => open(barber, slot, button));
      row.append(button);
    }
    $('grid').append(row);
  });
}

function open(barber, slot, button) {
  choice = { barber: barber.id, start: slot, service: service().dataset.service, date: $('date').value };
  document.querySelector('.pick')?.classList.remove('pick');
  button.classList.add('pick');
  $('summary').textContent = `${barber.name}, ${slot}`;
  $('error').textContent = '';
  $('form').hidden = false;
  $('done').hidden = true;
  $('confirm').showModal();
}

$('form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const body = { ...choice, ...Object.fromEntries(new FormData(event.target)) };
  const response = await fetch('/api/bookings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) {
    $('error').textContent = data.error;
    if (response.status === 409) loadDay();
    return;
  }
  $('done-text').textContent = `${data.service} with ${data.barber} on ${data.date} at ${data.start}.`;
  $('form').hidden = true;
  $('done').hidden = false;
  event.target.reset();
  loadDay();
});
$('cancel').addEventListener('click', () => $('confirm').close());
$('close').addEventListener('click', () => $('confirm').close());
$('date').addEventListener('change', loadDay);
document.querySelectorAll('[data-service]').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('[data-service]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  loadDay();
}));
loadDay();
