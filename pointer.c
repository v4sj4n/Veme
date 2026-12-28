/* Give GTK 3 and GTK 4 buttons a hand cursor, which GTK CSS cannot do.
 *
 * This is a GIO module because GTK 4 has no theme modules. Every GLib process
 * loads it, so it never links GTK: it looks the toolkit up at run time and does
 * nothing in processes without one. Cursors set by applications are kept. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <gio/gio.h>

#define LOAD(name) (name = dlsym(RTLD_DEFAULT, #name))

static GSettings *settings;
static int quick_retries = 20;

/* GTK 4 */
static gpointer (*gtk_widget_get_cursor)(gpointer);
static void (*gtk_widget_set_cursor_from_name)(gpointer, const char *);
static gpointer (*gtk_widget_get_first_child)(gpointer);
static gpointer (*gtk_widget_get_next_sibling)(gpointer);
static GListModel *(*gtk_window_get_toplevels)(void);

/* GTK 3 */
static gpointer (*gtk_button_get_event_window)(gpointer);
static gboolean (*gtk_widget_is_sensitive)(gpointer);
static gpointer (*gdk_window_get_cursor)(gpointer);
static void (*gdk_window_set_cursor)(gpointer, gpointer);
static gpointer (*gdk_window_get_display)(gpointer);
static gpointer (*gdk_cursor_new_from_name)(gpointer, const char *);

static gboolean
is_a(gpointer object, const char *name)
{
    GType type = g_type_from_name(name);
    return type && g_type_is_a(G_OBJECT_TYPE(object), type);
}

static gboolean
clickable(gpointer widget)
{
    if (is_a(widget, "GtkButton") || is_a(widget, "GtkCheckButton") ||
        is_a(widget, "GtkSwitch") || is_a(widget, "GtkModelButton") ||
        is_a(widget, "AdwButtonRow"))
        return TRUE;
    gboolean activatable = FALSE;
    if (is_a(widget, "AdwActionRow"))
        g_object_get(widget, "activatable", &activatable, NULL);
    return activatable;
}

static void
point(gpointer widget)
{
    if (clickable(widget) && !gtk_widget_get_cursor(widget) &&
        g_settings_get_boolean(settings, "hand-cursor"))
        gtk_widget_set_cursor_from_name(widget, "pointer");
}

static gboolean
on_map(GSignalInvocationHint *hint, guint n, const GValue *args, gpointer data)
{
    point(g_value_get_object(args));
    return TRUE;
}

static void
point_tree(gpointer widget)
{
    point(widget);
    for (gpointer w = gtk_widget_get_first_child(widget); w; w = gtk_widget_get_next_sibling(w))
        point_tree(w);
}

/* GTK 3 buttons have their own input windows, so set the cursor on entry. */
static gboolean
on_crossing(GSignalInvocationHint *hint, guint n, const GValue *args, gpointer enter)
{
    gpointer widget = g_value_get_object(args);
    gpointer window = is_a(widget, "GtkButton") ? gtk_button_get_event_window(widget) : NULL;
    if (!window)
        return TRUE;
    gpointer owned = g_object_get_data(window, "veme-cursor");
    gpointer current = gdk_window_get_cursor(window);
    if (!enter) {
        if (owned && owned == current)
            gdk_window_set_cursor(window, NULL);
        g_object_set_data(window, "veme-cursor", NULL);
    } else if (!current && gtk_widget_is_sensitive(widget) &&
               g_settings_get_boolean(settings, "hand-cursor")) {
        gpointer cursor = gdk_cursor_new_from_name(gdk_window_get_display(window), "pointer");
        if (cursor) {
            g_object_set_data_full(window, "veme-cursor", cursor, g_object_unref);
            gdk_window_set_cursor(window, cursor);
        }
    }
    return TRUE;
}

static gboolean
open_settings(void)
{
    g_autofree char *dir = g_build_filename(g_get_user_data_dir(), "gnome-shell",
        "extensions", "veme@v4sj4n", "schemas", NULL);
    g_autoptr(GSettingsSchemaSource) source =
        g_settings_schema_source_new_from_directory(dir, NULL, FALSE, NULL);
    g_autoptr(GSettingsSchema) schema = source ?
        g_settings_schema_source_lookup(source, "org.gnome.shell.extensions.veme", FALSE) : NULL;
    if (!schema || !g_settings_schema_has_key(schema, "hand-cursor"))
        return FALSE;
    settings = g_settings_new_full(schema, NULL, NULL);
    return TRUE;
}

static gboolean
start(gpointer data)
{
    guint (*major)(void) = dlsym(RTLD_DEFAULT, "gtk_get_major_version");
    /* GTK registers this class when it creates the first widget. A service such as the file
     * chooser can run for hours before that, so create the class as soon as GTK is ready. */
    gboolean (*initialized)(void) = dlsym(RTLD_DEFAULT, "gtk_is_initialized");
    GType (*widget_type)(void) = dlsym(RTLD_DEFAULT, "gtk_widget_get_type");
    gpointer (*display)(void) = dlsym(RTLD_DEFAULT, "gdk_display_get_default");
    gboolean ready = initialized ? initialized() : display && display();
    if (major && ready && widget_type)
        g_type_class_ref(widget_type());
    GType type = g_type_from_name("GtkWidget");
    /* Scripts, such as GNOME's extension settings, load GTK itself after this first runs. */
    if (!major || !type || !g_type_class_peek(type)) {
        if (quick_retries > 0) {
            quick_retries--;
            g_timeout_add(250, start, NULL);
        } else if (major) {
            g_timeout_add_seconds(10, start, NULL);
        }
        return G_SOURCE_REMOVE;
    }

    if (major() == 4) {
        if (LOAD(gtk_widget_get_cursor) && LOAD(gtk_widget_set_cursor_from_name) &&
            LOAD(gtk_widget_get_first_child) && LOAD(gtk_widget_get_next_sibling) &&
            LOAD(gtk_window_get_toplevels) && open_settings()) {
            g_signal_add_emission_hook(g_signal_lookup("map", type), 0, on_map, NULL, NULL);
            /* The first window can appear before the main loop reaches us. */
            GListModel *windows = gtk_window_get_toplevels();
            for (guint i = 0; i < g_list_model_get_n_items(windows); i++) {
                g_autoptr(GObject) window = g_list_model_get_item(windows, i);
                point_tree(window);
            }
        }
    } else if (major() == 3) {
        if (LOAD(gtk_button_get_event_window) && LOAD(gtk_widget_is_sensitive) &&
            LOAD(gdk_window_get_cursor) && LOAD(gdk_window_set_cursor) &&
            LOAD(gdk_window_get_display) && LOAD(gdk_cursor_new_from_name) && open_settings()) {
            g_signal_add_emission_hook(g_signal_lookup("enter-notify-event", type), 0,
                                       on_crossing, GINT_TO_POINTER(1), NULL);
            g_signal_add_emission_hook(g_signal_lookup("leave-notify-event", type), 0,
                                       on_crossing, NULL, NULL);
        }
    }
    return G_SOURCE_REMOVE;
}

G_MODULE_EXPORT void
g_io_vemepointer_load(GIOModule *module)
{
    g_type_module_use(G_TYPE_MODULE(module)); /* The hooks must stay in memory. */
    g_idle_add_full(G_PRIORITY_HIGH, start, NULL, NULL);
}

G_MODULE_EXPORT void
g_io_vemepointer_unload(GIOModule *module)
{
}

G_MODULE_EXPORT char **
g_io_vemepointer_query(void)
{
    return g_new0(char *, 1);
}
