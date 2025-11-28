document.addEventListener('DOMContentLoaded', function () {
  /* --- Done button handler --- */
  const doneBtn = document.querySelector('.done-button');
  if (doneBtn) {
    doneBtn.addEventListener('click', function () {
      // prefer server-provided prev_url, then document.referrer, then fallback to test editor index
      let prev = this.dataset.prevUrl && this.dataset.prevUrl.trim() ? this.dataset.prevUrl.trim() : document.referrer;
      if (!prev) {
        // fallback to admin panel if nothing available
        prev = "{{ url_for('admin_tools.test_editor') }}";
      }
      // force reload by appending cache-buster param
      const sep = prev.includes('?') ? '&' : '?';
      const target = prev + sep + '_reload=' + Date.now();
      // navigate (not history.back)
      window.location.href = target;
    });
  }

  /* --- existing AJAX save logic for translation forms --- */
  function showMessage(container, message, type) {
    let holder = container.querySelector('.ajax-msg-container');
    if (!holder) {
      holder = document.createElement('div');
      holder.className = 'ajax-msg-container';
      container.appendChild(holder);
    }
    holder.innerHTML = '';
    const node = document.createElement('div');
    node.className = 'ajax-msg ' + (type === 'success' ? 'success' : 'error');
    node.textContent = message;
    holder.appendChild(node);
    setTimeout(() => { if (holder) holder.innerHTML = ''; }, 4000);
  }

  document.querySelectorAll('form.translation-form').forEach(form => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const submitBtn = form.querySelector('button[type="submit"]');
      const originalBtnHtml = submitBtn.innerHTML;
      submitBtn.disabled = true;
      submitBtn.innerHTML = '{{ _("Saving...") }}';

      try {
        const formData = new FormData(form);
        const resp = await fetch(form.action, {
          method: 'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          body: formData
        });

        let json = {};
        try { json = await resp.json(); } catch (err) { showMessage(form, '{{ _("Invalid server response") }}', 'error'); return; }

        if (resp.ok && json.success) {
          showMessage(form, json.message || '{{ _("Saved") }}', 'success');
          if (json.text) {
            const ta = form.querySelector('textarea[name="translated_text"]');
            if (ta) ta.value = json.text;
          }
          if (json.question_id) form.dataset.questionId = json.question_id;
        } else {
          const errMsg = json.error || json.message || '{{ _("An error occurred") }}';
          showMessage(form, errMsg, 'error');
        }
      } catch (err) {
        showMessage(form, err.message || '{{ _("Network error") }}', 'error');
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalBtnHtml;
      }
    });
  });
});