/*
Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
*/

document.addEventListener('keydown', function(event) {
    // Prevent triggering shortcuts if user is typing in an input field
    const activeElem = document.activeElement;
    if (activeElem && (activeElem.tagName === 'INPUT' || activeElem.tagName === 'TEXTAREA' || activeElem.isContentEditable)) {
        return;
    }

    const key = event.key.toLowerCase();

    // Zoom In
    if (key === '+' || key === '=') {
        const btn = document.getElementById('btn-zoom-in');
        if (btn) btn.click();
    }
    // Zoom Out
    else if (key === '-' || key === '_') {
        const btn = document.getElementById('btn-zoom-out');
        if (btn) btn.click();
    }
    // Reset View
    else if (key === 'r') {
        const btn = document.getElementById('btn-reset');
        if (btn) btn.click();
    }
    // Cycle Layout
    else if (key === 'l') {
        const btn = document.getElementById('btn-layout');
        if (btn) btn.click();
    }
});

