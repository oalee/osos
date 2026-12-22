// The static list works without script. Search only the world groups.
(function () {
  var panel = document.querySelector('.levels');
  var controls = panel.querySelector('.filters');
  var fields = controls.querySelectorAll('input,select');
  var groups = Array.from(panel.querySelectorAll('.area'));
  function filter() {
    var term = fields[0].value.trim().toLowerCase();
    var area = fields[1].value, state = fields[2].value, total = 0;
    groups.forEach(function (group) {
      var match = !area || area === group.dataset.area;
      var rows = Array.from(group.querySelectorAll('li'));
      var results = rows.filter(function (row) {
        return match && (!state || row.dataset.state === state)
          && (row.textContent + ' ' + row.dataset.summary).toLowerCase().indexOf(term) !== -1;
      });
      var count = term || state ? results.length : Number(group.dataset.count);
      total += match ? count : 0;
      group.hidden = !match || (!count && !!(term || state));
      group.querySelector('h3 span').textContent = '(' + count + ')';
      var button = group.querySelector('button');
      var expanded = button && button.getAttribute('aria-expanded') === 'true';
      rows.forEach(function (row) { row.hidden = true; });
      results.slice(0, expanded ? results.length : 3).forEach(function (row) { row.hidden = false; });
      if (button) {
        button.hidden = results.length <= 3;
        button.textContent = expanded ? 'Show fewer' : 'All ' + results.length + ' ↓';
      }
    });
    panel.querySelector('[role=status]').textContent = total ? '' : 'No problems match these filters.';
  }
  controls.hidden = false;
  controls.addEventListener('input', filter);
  controls.addEventListener('change', filter);
  groups.forEach(function (group) {
    var button = group.querySelector('button');
    if (button) button.addEventListener('click', function () {
      button.setAttribute('aria-expanded', String(button.getAttribute('aria-expanded') !== 'true'));
      filter();
    });
  });
  filter();
})();
