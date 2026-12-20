import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {QuickMenuToggle} from 'resource:///org/gnome/shell/ui/quickSettings.js';

const UNIT = 'dotfiles-localsend.service';

export class Receiver {
    constructor(dir, menu) {
        const gicon = new Gio.FileIcon({file: dir.get_child('airdrop-symbolic.svg')});
        this.item = new QuickMenuToggle({title: 'AirDrop', gicon});
        this.item.menu.setHeader(gicon, 'AirDrop', 'LocalSend on your local network');
        this.item.menu.addAction('Open LocalSend', () => {
            menu.close();
            const app = Gio.DesktopAppInfo.new('org.localsend.localsend_app.desktop');
            if (app)
                app.launch([], global.create_app_launch_context(0, -1));
            else
                Main.notifyError('LocalSend', 'The desktop launcher is missing.');
        });
        this.item.menu.addAction('Received Files', () => {
            menu.close();
            const launcher = GLib.build_filenamev([GLib.get_home_dir(), '.local', 'bin', 'localsend']);
            try {
                const open = Gio.Subprocess.new([launcher, '--received'], Gio.SubprocessFlags.NONE);
                open.wait_async(null, (proc, result) => {
                    if (!proc.wait_finish(result) || !proc.get_successful())
                        Main.notifyError('LocalSend', 'Could not open the receiving folder.');
                });
            } catch (e) {
                Main.notifyError('LocalSend', e.message);
            }
        });
        this.item.connect('clicked', () => this._toggle());
        menu.addItem(this.item);
        this._request = 0;
        this._busy = false;
        this.refresh();
    }

    // No background polling or network calls from Shell.
    async _systemctl(...args) {
        const proc = Gio.Subprocess.new(['systemctl', '--user', '--quiet', ...args, UNIT],
            Gio.SubprocessFlags.STDERR_SILENCE);
        return new Promise((resolve, reject) => {
            proc.wait_async(null, (source, res) => {
                try {
                    source.wait_finish(res);
                    resolve(source.get_successful());
                } catch (e) {
                    reject(e);
                }
            });
        });
    }

    async refresh() {
        if (this._busy)
            return;
        const request = ++this._request;
        const on = await this._systemctl('is-active').catch(() => false);
        if (!this.item || request !== this._request)
            return;
        this.item.checked = on;
        this.item.subtitle = on ? 'LocalSend · On' : 'LocalSend · Off';
        this.item.reactive = true;
    }

    async _toggle() {
        if (this._busy)
            return;
        this._busy = true;
        this._request++;
        this.item.reactive = false;
        try {
            const on = await this._systemctl('is-active');
            if (!await this._systemctl(on ? 'disable' : 'enable', '--now'))
                Main.notifyError('LocalSend', 'Could not change receiving. Check the user service.');
        } catch (e) {
            Main.notifyError('LocalSend', e.message);
        } finally {
            this._busy = false;
            if (this.item)
                this.refresh();
        }
    }

    destroy() {
        this.item.menu.destroy();
        this.item.destroy();
        this.item = null;
    }
}
