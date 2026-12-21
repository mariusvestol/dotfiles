import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';

import {Extension, InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import {PopupAnimation} from 'resource:///org/gnome/shell/ui/boxpointer.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {QuickToggle} from 'resource:///org/gnome/shell/ui/quickSettings.js';

import {Editor} from './editor.js';
import {Receiver} from './receiver.js';

const CENTER = Clutter.ActorAlign.CENTER;

function captureScreen(menu) {
    // Let the compositor remove the popup before Flameshot captures the screen.
    menu.close(PopupAnimation.NONE);
    global.compositor.get_laters().add(Meta.LaterType.BEFORE_REDRAW, () => {
        const launcher = GLib.build_filenamev([GLib.get_home_dir(), '.local', 'bin', 'flameshot-capture']);
        try {
            if (!GLib.find_program_in_path('flameshot'))
                throw new Error('Install Flameshot with ./setup.sh --only flameshot');
            Gio.Subprocess.new([launcher], Gio.SubprocessFlags.NONE);
        } catch (e) {
            Main.notifyError('Flameshot', e.message);
        }
        return GLib.SOURCE_REMOVE;
    });
}

// Retain the real toggle, its bindings and GNOME's own network/device menu.
class Control {
    constructor(item, label, icon, hint) {
        this.item = item;
        this.label = label;
        this.icon = icon;
        this._button = item._menuButton ? item._box.get_first_child() : item;
        const glyph = this._button._icon;
        this._original = {
            align: item.x_align, expand: glyph.x_expand, iconAlign: glyph.x_align,
            accessible: this._button.accessible_name,
        };
        if (item._menuButton) {
            this._menuVisibility = item.connect_after('notify::menu-enabled', () => {
                if (this.round)
                    item._menuButton.hide();
            });
        }
        this._press = this._button.connect('button-press-event', (_, event) => {
            if (this.round && event.get_button() === 3 && item.menu && item.menuEnabled) {
                item.menu.open();
                return Clutter.EVENT_STOP;
            }
            return Clutter.EVENT_PROPAGATE;
        });
        this._hover = this._button.connect('notify::hover', () => {
            if (!this.round)
                return;
            const text = [label, item.subtitle].filter(Boolean).join(' · ');
            hint.text = this._button.hover ? text : '';
        });
    }

    setRound(round) {
        if (this.round === round)
            return;
        this.round = round;
        const {item, _button: button, _original: orig} = this;
        if (round)
            item.add_style_class_name('cc-round');
        else
            item.remove_style_class_name('cc-round');
        item.x_align = round ? CENTER : orig.align;
        button._box.get_last_child().visible = !round;
        button._icon.x_expand = round || orig.expand;
        button._icon.x_align = round ? CENTER : orig.iconAlign;
        button.accessible_name = round ? this.label : orig.accessible;
        if (item._menuButton)
            item._menuButton.visible = !round && item.menuEnabled;
    }

    restore() {
        if (this._menuVisibility)
            this.item.disconnect(this._menuVisibility);
        this._button.disconnect(this._press);
        this._button.disconnect(this._hover);
        this.setRound(false);
    }
}

export default class ControlCenter extends Extension {
    enable() {
        this._quick = Main.panel.statusArea.quickSettings;
        // Network and Bluetooth indicators are imported asynchronously at login.
        if (this._quick._system)
            this._install();
        else
            this._ready = Main.layoutManager.connect('startup-complete', () => this._install());
    }

    _install() {
        const q = this._quick;
        const menu = q.menu;
        const grid = menu._grid;
        const layout = grid.layout_manager;
        if (!q._system || layout.nColumns !== 2)
            return;
        grid.add_style_class_name('cc-compact');
        this._settings = this.getSettings();
        this._controls = new Map();
        this._original = grid.get_children();
        // A third-party item (for example the Music player) can be destroyed
        // before disable(). Do not try to restore a disposed actor.
        this._removed = grid.connect('child-removed', (_, actor) => {
            if (![...this._controls.values()].some(ctrl => ctrl.item === actor))
                this._original = this._original.filter(item => item !== actor);
        });
        this._receiver = new Receiver(this.dir, menu);

        this._footer = new St.BoxLayout({style_class: 'cc-footer'});
        this._hint = new St.Label({
            x_expand: true, y_align: CENTER, style_class: 'cc-hint',
        });
        this._footer.add_child(this._hint);
        const edit = new St.Button({
            style_class: 'cc-action', label: 'Edit Controls', can_focus: true, y_align: CENTER,
        });
        edit.connect('clicked', () => this._edit());
        this._footer.add_child(edit);
        menu.box.add_child(this._footer);

        const add = (key, item, label, icon) => {
            if (item)
                this._controls.set(key, new Control(item, label, icon, this._hint));
        };
        add('wifi', q._network?._wirelessToggle, 'Wi-Fi', 'network-wireless-signal-excellent-symbolic');
        add('bluetooth', q._bluetooth?.quickSettingsItems[0], 'Bluetooth', 'bluetooth-active-symbolic');
        add('drop', this._receiver.item, 'AirDrop');
        add('airplane', q._rfkill._rfkillToggle, 'Airplane', 'airplane-mode-symbolic');
        add('power', q._powerProfiles.quickSettingsItems[0], 'Power', 'power-profile-balanced-symbolic');
        add('night', q._nightLight.quickSettingsItems[0], 'Night Light', 'night-light-symbolic');
        add('dark', q._darkMode.quickSettingsItems[0], 'Dark Style', 'weather-clear-night-symbolic');

        // Keep the native actions and their session policy bindings alive
        // outside the header, even when the user hides their tiles.
        const header = q._system._systemItem.child;
        this._headerItems = [];
        this._extras = [];
        const actions = [
            ['screenshot', 'Flameshot', 'screenshooter-symbolic'],
            ['settings', 'Settings', 'preferences-system-symbolic'],
            ['lock', 'Lock', 'system-lock-screen-symbolic'],
        ];
        header.get_children().forEach((source, index) => {
            if (!source.has_style_class_name?.('icon-button'))
                return;
            const action = actions.find(([key, , icon]) => key === 'settings'
                ? source._settingsApp?.get_id() === 'org.gnome.Settings.desktop'
                : source.icon_name === icon);
            if (!action)
                return;
            const [key, title, iconName] = action;
            const item = new QuickToggle({title, iconName});
            source.bind_property('visible', item, 'visible', GObject.BindingFlags.SYNC_CREATE);
            item.connect('clicked', () => {
                if (key === 'screenshot')
                    captureScreen(menu);
                else
                    source.emit('clicked', 1);
            });
            this._headerItems.push({source, index});
            header.remove_child(source);
            this._extras.push(item);
            add(key, item, title, iconName);
        });

        const focus = new QuickToggle({
            title: 'Do Not Disturb', iconName: 'notifications-disabled-symbolic',
            toggleMode: true,
        });
        const notifications = new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'});
        notifications.bind('show-banners', focus, 'checked', Gio.SettingsBindFlags.INVERT_BOOLEAN);
        this._extras.push(focus);
        add('focus', focus, 'Focus', focus.iconName);
        const apps = Shell.AppSystem.get_default();
        for (const [key, label, icon, desktop] of [
            ['clock', 'Clock', 'alarm-symbolic', 'org.gnome.clocks.desktop'],
            ['calculator', 'Calculator', 'accessories-calculator-symbolic', 'org.gnome.Calculator.desktop'],
            ['music', 'Music', 'audio-x-generic-symbolic', 'org.gnome.Music.Mod.desktop'],
        ]) {
            const app = apps.lookup_app(desktop);
            if (!app)
                continue;
            const item = new QuickToggle({title: label, iconName: icon});
            item.connect('clicked', () => {
                menu.close();
                app.activate();
            });
            this._extras.push(item);
            add(key, item, label, icon);
        }

        this._injections = new InjectionManager();
        // Keep GNOME's submenu animation, focus and dismissal. Only suppress
        // the brightness effect on the rest of this Quick Settings menu.
        // A previous fade may still be running when the extension is enabled.
        menu._boxPointer.remove_transition('@effects.dim.brightness');
        menu._dimEffect.set_brightness(0);
        menu._dimEffect.enabled = false;
        this._injections.overrideMethod(menu, '_setDimmed', () => () => {});

        // Interpret the original spans in half-columns. This also covers sliders
        // and the Music player added after login, without touching their metadata.
        layout.nColumns = 4;
        this._injections.overrideMethod(layout, '_getColSpan', original =>
            function (container, child) {
                if (child.has_style_class_name?.('cc-round'))
                    return 1;
                return Math.min(4, original.call(this, container, child) * 2);
            });
        this._changed = this._settings.connect('changed::layout', () => this._apply());
        this._open = menu.connect('open-state-changed', (_, open) => {
            if (open)
                this._receiver.refresh();
            else
                this._finish();
        });
        this._apply();
    }

    _apply() {
        const grid = this._quick.menu._grid;
        const remaining = new Map(this._controls);
        let after = this._quick._system.quickSettingsItems.at(-1);
        for (const entry of this._settings.get_strv('layout')) {
            const [key, size] = entry.split(':');
            const control = remaining.get(key);
            if (!control)
                continue;
            remaining.delete(key);
            control.setRound(size !== 'wide');
            const {item} = control;
            if (!item.get_parent())
                grid.add_child(item);
            grid.set_child_above_sibling(item, after);
            after = item;
        }
        // Don't override a hardware-driven visibility binding when hiding a tile.
        for (const {item} of remaining.values()) {
            if (item.get_parent() === grid)
                grid.remove_child(item);
        }
        grid.layout_manager.layout_changed();
    }

    _edit() {
        const menu = this._quick.menu;
        if (this._editor)
            return;
        menu._activeMenu?.close();
        this._footer.hide();
        menu._grid.hide();
        this._editor = new Editor(menu, this._settings, this._controls, () => this._finish());
    }

    _finish() {
        this._hint.text = '';
        if (!this._editor)
            return;
        this._editor.destroy();
        this._editor = null;
        this._quick.menu._grid.show();
        this._footer.show();
    }

    disable() {
        if (this._ready) {
            Main.layoutManager.disconnect(this._ready);
            this._ready = 0;
        }
        if (!this._receiver)
            return;
        const menu = this._quick.menu;
        const grid = menu._grid;
        menu.disconnect(this._open);
        grid.disconnect(this._removed);
        this._settings.disconnect(this._changed);
        this._finish();
        if (this._receiver.item.menu.isOpen)
            this._receiver.item.menu.close(0);
        grid.remove_style_class_name('cc-compact');
        this._injections.clear();
        if (menu._activeMenu?.isOpen)
            menu._setDimmed(true);
        grid.layout_manager.nColumns = 2;
        const moved = new Set();
        for (const control of this._controls.values()) {
            control.restore();
            moved.add(control.item);
        }
        let next = null;
        for (const item of this._original.reverse()) {
            if (moved.has(item)) {
                if (!item.get_parent())
                    grid.add_child(item);
                grid.set_child_below_sibling(item, next);
            }
            if (item.get_parent() === grid)
                next = item;
        }
        for (const item of this._extras)
            item.destroy();
        this._extras = [];
        for (const {source, index} of this._headerItems)
            this._quick._system._systemItem.child.insert_child_at_index(source, index);
        this._headerItems = [];
        this._receiver.destroy();
        this._receiver = null;
        this._footer.destroy();
        this._controls.clear();
        this._original = null;
        this._settings = null;
        this._quick = null;
        grid.layout_manager.layout_changed();
    }
}
