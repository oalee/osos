// The static pages keep every link available without JavaScript.
(function () {
  var panel = document.querySelector('.browse-preview');
  var controls = panel.querySelector('.filters');
  var fields = controls.querySelectorAll('input,select');
  var lists = Array.from(panel.querySelectorAll('ul'));
  function filter() {
    var term = fields[0].value.trim().toLowerCase();
    var level = fields[1].value, area = fields[2].value, state = fields[3].value;
    var active = term || level || area || state;
    var total = 0;
    lists.forEach(function (list) {
      var group = list.closest('.area');
      var title = group && group.querySelector('h3 a');
      var matchesGroup = title && title.textContent.toLowerCase().indexOf(term) !== -1;
      var rows = Array.from(list.children);
      var matches = rows.filter(function (row) {
        return (!level || row.dataset.level === level) && (!area || row.dataset.area === area)
          && (!state || row.dataset.state === state)
          && (matchesGroup || row.querySelector('a').textContent.toLowerCase().indexOf(term) !== -1);
      });
      total += matches.length;
      rows.forEach(function (row) { row.hidden = true; });
      var button = group && group.querySelector('button');
      var expanded = button && button.getAttribute('aria-expanded') === 'true';
      matches.slice(0, button && !expanded ? 3 : matches.length).forEach(function (row) { row.hidden = false; });
      if (group) {
        group.hidden = !matches.length;
        group.querySelector('h3 span').textContent = '(' + (active ? matches.length : group.dataset.count) + ')';
      }
      if (button) {
        button.hidden = matches.length <= 3;
        button.textContent = expanded ? 'Show fewer' : 'All ' + matches.length + ' ↓';
      }
    });
    panel.querySelector('[role=status]').textContent = total || !active ? '' : 'No matches on this page.';
  }
  controls.addEventListener('input', filter);
  controls.addEventListener('change', filter);
  Array.from(panel.querySelectorAll('button.all')).forEach(function (button) {
    button.addEventListener('click', function () {
      button.setAttribute('aria-expanded', String(button.getAttribute('aria-expanded') !== 'true'));
      filter();
    });
  });
  controls.hidden = false;
  filter();
})();
