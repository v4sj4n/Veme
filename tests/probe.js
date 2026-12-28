        let phase = 0;
        GLib.timeout_add(GLib.PRIORITY_DEFAULT, 2000, () => {
            const expected = phase === 1 ? 1 : 2;
            if (dock._docks.size !== expected)
                throw new Error(`Expected ${expected} desktop docks, got ${dock._docks.size}`);
            for (const style of [dock.overview, ...Array.from(dock._docks.values(), d => d.style)]) {
                const zoom = phase === 1 ? 1 : 2.12;
                let checked = 0;
                for (const {base} of style._prepared.values()) {
                    if (!base)
                        continue;
                    const texture = base.icon.get_first_child()?.content;
                    const pixels = texture?.get_preferred_size()[1];
                    if (base.icon.width !== base.iconSize || pixels !== Math.ceil(base.iconSize * zoom))
                        throw new Error(`Unexpected layout/texture: ${base.icon.width}/${pixels} at ${zoom}`);
                    checked++;
                }
                if (checked < 3)
                    throw new Error('No application icons tested');
            }
            if (++phase === 3) {
                this.disable();
                console.log('Veme smoke test passed');
                return GLib.SOURCE_REMOVE;
            }
            settings.set_boolean('all-displays', phase !== 1);
            settings.set_int('magnification', phase === 1 ? 0 : 112);
            return GLib.SOURCE_CONTINUE;
        });
