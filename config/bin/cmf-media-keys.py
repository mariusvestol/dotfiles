"""Disable only the playback controls of locally paired CMF Buds 2 Plus."""
import logging

BLUEZ = "org.bluez"
DEVICE = "org.bluez.Device1"
CONTROL = "org.bluez.MediaControl1"
MANAGER = "org.freedesktop.DBus.ObjectManager"
AVRCP = "0000110e-0000-1000-8000-00805f9b34fb"


def disable_controls(device, props):
    info = props.GetAll(DEVICE)
    if info.get("Name") != "CMF Buds 2 Plus" or not info.get("Paired"):
        return
    if props.Get(CONTROL, "Connected"):
        device.DisconnectProfile(AVRCP, dbus_interface=DEVICE, timeout=5)


def main():
    import dbus
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    pending = set()

    def disconnect(path, attempt):
        pending.discard(path)
        try:
            device = bus.get_object(BLUEZ, path, introspect=False)
            disable_controls(device, dbus.Interface(device, dbus.PROPERTIES_IFACE))
        except dbus.DBusException as exc:
            # BlueZ may still be setting up the profile during pairing.
            if attempt < 3:
                schedule(path, attempt + 1)
            else:
                logging.warning("CMF controls unavailable: %s", exc.get_dbus_name())
        return GLib.SOURCE_REMOVE

    def schedule(path, attempt=0):
        if path not in pending:
            pending.add(path)
            GLib.timeout_add(200 if not attempt else 1000 * attempt,
                             disconnect, path, attempt)

    def changed(interface, properties, invalidated, path):
        if ((interface == CONTROL and properties.get("Connected")) or
                (interface == DEVICE and properties.get("Paired"))):
            schedule(path)

    def added(path, interfaces):
        if CONTROL in interfaces:
            schedule(path)

    for interface in (CONTROL, DEVICE):
        bus.add_signal_receiver(changed, "PropertiesChanged", dbus.PROPERTIES_IFACE,
                                bus_name=BLUEZ, arg0=interface, path_keyword="path")
    bus.add_signal_receiver(added, "InterfacesAdded", MANAGER, bus_name=BLUEZ)
    if bus.name_has_owner(BLUEZ):
        root = bus.get_object(BLUEZ, "/", introspect=False)
        for path, interfaces in root.GetManagedObjects(dbus_interface=MANAGER).items():
            added(path, interfaces)
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
