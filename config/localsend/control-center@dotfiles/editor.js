import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';

import * as DND from 'resource:///org/gnome/shell/ui/dnd.js';

const CENTER = Clutter.ActorAlign.CENTER;

function button(label, callback, style = 'cc-action') {
    const widget = new St.Button({
        label, can_focus: true, style_class: style,
    });
    widget.connect('clicked', callback);
    return widget;
}

export class Editor {
    constructor(menu, settings, controls, finish) {
        this._settings = settings;
        this._controls = controls;
        this._entries = settings.get_strv('layout');
        this.actor = new St.BoxLayout({vertical: true, style_class: 'cc-editor'});
        menu.box.add_child(this.actor);
        const toolbar = new St.BoxLayout({style_class: 'cc-toolbar'});
        toolbar.add_child(button('Reset', () => {
            this._entries = settings.get_default_value('layout').deep_unpack();
            this._render();
        }));
        toolbar.add_child(new St.Label({
            text: 'Control Center', style_class: 'cc-heading', x_expand: true,
            x_align: CENTER, y_align: CENTER,
        }));
        toolbar.add_child(button('Done', () => {
            this._settings.set_strv('layout', this._entries);
            finish();
        }, 'button default cc-done'));
        this.actor.add_child(toolbar);
        this._tiles = new St.BoxLayout({vertical: true, style_class: 'cc-tiles'});
        this.actor.add_child(this._tiles);
        this.actor.add_child(new St.Label({
            text: 'Drag to move  ·  Click to resize', x_align: CENTER, style_class: 'cc-tip',
        }));
        this._render();
    }

    _render(focus = null) {
        this._tiles.destroy_all_children();
        const chosen = new Set(this._entries.map(entry => entry.split(':')[0]));
        const available = [...this._controls.keys()].filter(key => !chosen.has(key));
        this._section(this._entries, true, focus);
        if (available.length) {
            this._tiles.add_child(new St.Label({text: 'Add Controls', style_class: 'cc-heading'}));
            this._section(available, false, focus);
        }
    }

    _section(entries, selected, focus) {
        let row;
        let used = 4;
        entries.forEach((entry, index) => {
            const [key, wide] = entry.split(':');
            const control = this._controls.get(key);
            if (!control)
                return;
            const span = wide ? 2 : 1;
            if (used + span > 4) {
                row = new St.BoxLayout({style_class: 'cc-row'});
                this._tiles.add_child(row);
                used = 0;
            }
            used += span;
            const {label, icon, item} = control;
            const tile = new St.Widget({
                layout_manager: new Clutter.BinLayout(),
                style_class: wide ? 'cc-slot cc-wide' : 'cc-slot',
            });
            row.add_child(tile);
            const action = () => {
                if (selected)
                    this._entries[index] = wide ? key : key + ':wide';
                else
                    this._entries.push(key);
                this._render(key);
            };
            const face = new St.Button({
                can_focus: true, x_expand: true, y_expand: true,
                x_align: CENTER, y_align: Clutter.ActorAlign.START,
                style_class: 'quick-toggle button cc-face', accessible_name: (selected ? 'Resize ' : 'Add ') + label,
            });
            if (selected && item.checked)
                face.add_style_pseudo_class('checked');
            const body = new St.BoxLayout({style_class: 'cc-face-content', x_align: CENTER});
            body.add_child(new St.Icon({
                ...(key === 'drop' ? {gicon: item.gicon} : {icon_name: icon}),
                icon_size: 22, y_align: CENTER,
            }));
            const title = new St.Label({text: label, style_class: 'cc-name', y_align: CENTER});
            if (wide)
                body.add_child(title);
            else {
                title.set({x_expand: true, y_expand: true, x_align: CENTER, y_align: Clutter.ActorAlign.END});
                tile.add_child(title);
            }
            face.set_child(new St.Bin({child: body, x_align: CENTER, y_align: CENTER}));
            tile.add_child(face);
            face.connect('clicked', action);
            this._draggable(face, tile, key, selected ? index : -1);
            if (selected)
                face.connect('popup-menu', action);
            const badge = button(selected ? '−' : '+', () => {
                if (selected) {
                    this._entries.splice(index, 1);
                    this._render();
                } else {
                    action();
                }
            }, 'cc-action cc-badge');
            badge.set({
                x_expand: true, y_expand: true,
                x_align: Clutter.ActorAlign.START, y_align: Clutter.ActorAlign.START,
                accessible_name: (selected ? 'Remove ' : 'Add ') + label,
            });
            tile.add_child(badge);
            if (focus === key)
                face.grab_key_focus();
        });
    }

    _move(from, to) {
        if (from === to || to < 0 || to >= this._entries.length)
            return;
        const [entry] = this._entries.splice(from, 1);
        this._entries.splice(to, 0, entry);
        this._render(entry.split(':')[0]);
    }

    _draggable(face, tile, key, index) {
        face._delegate = {
            editor: this, key, index,
            getDragActor: () => new Clutter.Clone({
                source: face, width: face.width, height: face.height,
            }),
            getDragActorSource: () => face,
        };
        tile._delegate = {
            handleDragOver: src => src?.editor === this && (index >= 0 || src.index >= 0)
                ? DND.DragMotionResult.MOVE_DROP : DND.DragMotionResult.CONTINUE,
            acceptDrop: src => {
                if (src?.editor !== this || (index < 0 && src.index < 0))
                    return false;
                // Finish Shell's drag before replacing either actor.
                GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                    if (!this.actor)
                        return GLib.SOURCE_REMOVE;
                    if (src.index < 0) {
                        this._entries.splice(index, 0, src.key);
                        this._render(src.key);
                    } else if (index < 0) {
                        this._entries.splice(src.index, 1);
                        this._render();
                    } else {
                        this._move(src.index, index);
                    }
                    return GLib.SOURCE_REMOVE;
                });
                return true;
            },
        };
        DND.makeDraggable(face, {dragActorOpacity: 205});
        if (index < 0)
            return;
        face.connect('key-press-event', (_, event) => {
            if (!(event.get_state() & Clutter.ModifierType.CONTROL_MASK))
                return Clutter.EVENT_PROPAGATE;
            const sym = event.get_key_symbol();
            if (![Clutter.KEY_Left, Clutter.KEY_Right].includes(sym))
                return Clutter.EVENT_PROPAGATE;
            this._move(index, index + (sym === Clutter.KEY_Left ? -1 : 1));
            return Clutter.EVENT_STOP;
        });
    }

    destroy() {
        this.actor.destroy();
        this.actor = null;
    }
}
