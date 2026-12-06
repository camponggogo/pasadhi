(() => {
  const versionLabel = document.querySelector('[data-release-version]');
  const mirrorHeading = document.querySelector('#download .release-table tbody th');
  const releaseLink = document.querySelector('[data-mirror-label]');
  const versionPattern = /^v(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})$/;
  const mirrored = mirrorHeading?.textContent.trim().split(/\s+/).at(-1);

  function display(version) {
    versionLabel.textContent = version;
    versionLabel.hidden = false;
  }

  function newer(candidate, current) {
    const digits = candidate.slice(1).split('.').map(Number);
    const baseline = current.slice(1).split('.').map(Number);
    const difference = digits.findIndex((value, index) => value !== baseline[index]);
    return difference !== -1 && digits[difference] > baseline[difference];
  }

  if (versionPattern.test(mirrored)) display(mirrored);
  fetch('https://api.github.com/repos/camponggogo/pasadhi/releases/latest', {
    credentials: 'omit',
    redirect: 'error',
    signal: AbortSignal.timeout(4500),
  }).then(async response => {
    if (!response.ok) return;
    const release = await response.json();
    const tag = release?.tag_name;
    if (typeof tag !== 'string' || !versionPattern.test(tag) ||
        release.draft !== false || release.prerelease !== false) return;
    if (!versionPattern.test(mirrored) || newer(tag, mirrored)) {
      display(tag);
      if (mirrorHeading && versionPattern.test(mirrored)) {
        mirrorHeading.textContent = `${releaseLink.dataset.mirrorLabel} · ${mirrored}`;
      }
    }
  }).catch(() => {
    // The checked-in download table remains usable when GitHub is unavailable.
  });

  document.querySelectorAll('.copy-btn[data-copy-target]').forEach(button => {
    button.addEventListener('click', async () => {
      const target = document.getElementById(button.dataset.copyTarget);
      if (!target) return;
      const original = button.textContent;
      try {
        await navigator.clipboard.writeText(target.textContent.trim());
        button.textContent = button.dataset.copiedLabel || 'Copied';
        setTimeout(() => { button.textContent = original; }, 1800);
      } catch {
        // Clipboard permission unavailable; user can select the code block directly.
      }
    });
  });
})();
