(() => {
    const presets = [
        { label: 'Gold bauble', left_percent: 12, size_vw: 4, fall_duration_seconds: 13, delay_seconds: 0, order: 0 },
        { label: 'Gold star', left_percent: 28, size_vw: 5, fall_duration_seconds: 12, delay_seconds: 4, order: 1 },
        { label: 'Holly sprig', left_percent: 72, size_vw: 6, fall_duration_seconds: 14, delay_seconds: 8, order: 2 },
        { label: 'Gold bell', left_percent: 88, size_vw: 3, fall_duration_seconds: 16, delay_seconds: 12, order: 3 },
        { label: 'Red ornament', left_percent: 18, size_vw: 5, fall_duration_seconds: 13, delay_seconds: 16, order: 4 },
        { label: 'Silver star', left_percent: 60, size_vw: 4, fall_duration_seconds: 14, delay_seconds: 20, order: 5 },
        { label: 'Pine sprig', left_percent: 36, size_vw: 7, fall_duration_seconds: 17, delay_seconds: 24, order: 6 },
        { label: 'Small bell', left_percent: 80, size_vw: 3, fall_duration_seconds: 11, delay_seconds: 28, order: 7 },
    ];

    const presetForIndex = (index) => {
        if (index < presets.length) {
            return presets[index];
        }
        const cycle = index - presets.length;
        return {
            label: `Decoration ${index + 1}`,
            left_percent: 10 + (cycle * 17) % 81,
            size_vw: 3 + cycle % 7,
            fall_duration_seconds: 10 + cycle % 9,
            delay_seconds: (cycle * 4) % 61,
            order: index,
        };
    };

    document.addEventListener('formset:added', (event) => {
        if (event.detail.formsetName !== 'decorations') {
            return;
        }
        const match = /^decorations-(\d+)$/.exec(event.target.id);
        if (!match) {
            return;
        }
        const row = event.target;
        const preset = presetForIndex(Number(match[1]));
        Object.entries(preset).forEach(([name, value]) => {
            const field = row.querySelector(`[name$="-${name}"]`);
            if (field) {
                field.value = value;
            }
        });
    });
})();
