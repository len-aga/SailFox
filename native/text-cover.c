/* Sailfish cover for the GTK browser window. */
#include <gtk/gtk.h>
#include <gdk/gdkwayland.h>
#include <wayland-client.h>
#include <dlfcn.h>
#include <glib-unix.h>
#include <signal.h>
#include <string.h>
#include "display-watch.h"

static struct wl_proxy *extension;
static GQuark cover_key;
static struct wl_proxy *browser_surface;
static const struct wl_interface extended;
static const struct wl_interface *const get_types[] = { &extended, &wl_surface_interface };
static const struct wl_message extension_requests[] = {
    { "get_extended_surface", "no", (const struct wl_interface **)get_types }
};
static const struct wl_interface extension_interface = {
    "qt_surface_extension", 1, 1, extension_requests, 0, NULL
};
static const struct wl_message extended_requests[] = {
    { "update_generic_property", "sa", NULL },
    { "set_content_orientation_mask", "i", NULL },
    { "set_window_flags", "i", NULL }, { "raise", "", NULL }
};
static const struct wl_message extended_events[] = {
    { "onscreen_visibility", "i", NULL }, { "set_generic_property", "sa", NULL },
    { "close", "", NULL }
};
static const struct wl_interface extended = {
    "qt_extended_surface", 1, 4, extended_requests, 3, extended_events
};

static void visibility(void *data, struct wl_proxy *proxy, int32_t value) {}
static void property(void *data, struct wl_proxy *proxy, const char *name, struct wl_array *value) {}
static void close_cover(void *data, struct wl_proxy *proxy)
{
    // Let Gecko handle delete-event, including unsaved forms and session restore.
    GtkWidget *window = GTK_WIDGET(data);
    if (!gtk_widget_in_destruction(window) && gtk_widget_get_realized(window))
        gtk_window_close(GTK_WINDOW(window));
}
static void (*listeners[])(void) = {
    (void (*)(void))visibility, (void (*)(void))property, (void (*)(void))close_cover
};

static void global(void *data, struct wl_registry *registry, uint32_t name,
                   const char *interface, uint32_t version)
{
    if (!strcmp(interface, extension_interface.name))
        extension = wl_registry_bind(registry, name, &extension_interface, 1);

}
static void global_remove(void *data, struct wl_registry *registry, uint32_t name) {}
static const struct wl_registry_listener registry_listener = { global, global_remove };

static struct wl_proxy *attach(GtkWidget *widget)
{
    struct wl_surface *surface = gdk_wayland_window_get_wl_surface(gtk_widget_get_window(widget));
    if (!surface)
        return NULL;
    struct wl_proxy *proxy = wl_proxy_marshal_constructor(extension, 0, &extended, NULL, surface);
    wl_proxy_add_listener(proxy, listeners, widget);
    g_object_set_data_full(G_OBJECT(widget), "sailfox-extended-surface", proxy,
                           (GDestroyNotify)wl_proxy_destroy);
    return proxy;
}

static gboolean draw(GtkWidget *widget, cairo_t *cr, gpointer data)
{
    int width = gtk_widget_get_allocated_width(widget);
    int height = gtk_widget_get_allocated_height(widget);
    cairo_set_source_rgb(cr, 0.10, 0.25, 0.35);
    cairo_paint(cr);
    cairo_select_font_face(cr, "sans-serif", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_NORMAL);
    cairo_set_font_size(cr, MIN(width, height) * 0.16);
    cairo_text_extents_t text;
    cairo_text_extents(cr, "SailFox", &text);
    double center = height / 2.0;
    static cairo_surface_t *logo;
    if (!logo)
        logo = cairo_image_surface_create_from_png(
            "/usr/share/icons/hicolor/172x172/apps/harbour-sailfox-boat-fox.png");
    if (cairo_surface_status(logo) == CAIRO_STATUS_SUCCESS && width > 0 && height > 0) {
        double size = MIN(width, height) * 0.52;
        double gap = size * 0.18;
        double top = center - (size + gap + text.height) / 2;
        cairo_save(cr);
        cairo_translate(cr, (width - size) / 2, top);
        cairo_scale(cr, size / cairo_image_surface_get_width(logo),
                    size / cairo_image_surface_get_height(logo));
        cairo_set_source_surface(cr, logo, 0, 0);
        cairo_paint(cr);
        cairo_restore(cr);
        center = top + size + gap + text.height / 2;
    }
    cairo_move_to(cr, (width - text.width) / 2 - text.x_bearing,
                  center - text.height / 2 - text.y_bearing);
    cairo_set_source_rgb(cr, 1, 1, 1);
    cairo_show_text(cr, "SailFox");
    return TRUE;
}

static gboolean raise_browser(gpointer data)
{
    if (browser_surface)
        wl_proxy_marshal(browser_surface, 3);
    return G_SOURCE_CONTINUE;
}

static void browser_destroyed(GtkWidget *widget, gpointer surface)
{
    g_object_set_data(G_OBJECT(widget), "sailfox-extended-surface", NULL);
    if (browser_surface == surface)
        browser_surface = NULL;
}

static void create_cover(GtkWidget *browser)
{
    /* Gecko paints the live browser in a Wayland subsurface above GTK's
       top-level buffer. Lipstick's thumbnail uses that top-level buffer. */
    g_signal_connect_after(browser, "draw", G_CALLBACK(draw), NULL);
    struct wl_proxy *main = attach(browser);
    if (main) {
        browser_surface = main;
        g_signal_connect(browser, "destroy", G_CALLBACK(browser_destroyed), main);
    }
}

static void initialize_cover(void)
{
    if (cover_key)
        return;
    // GTK creates native file dialogs internally. Scope these rules to the
    // chooser and its dialog actions, leaving Gecko and other windows alone.
    GtkCssProvider *picker = gtk_css_provider_new();
    gtk_css_provider_load_from_data(picker,
        "filechooser, filechooser *, .sailfox-picker * { font-size: 29px; }"
        ".sailfox-picker entry.search { font-size: 22px; }"
        "filechooser treeview { -GtkTreeView-vertical-separator: 54; }"
        "filechooser button, filechooser entry, .sailfox-picker button, "
        ".sailfox-picker entry { min-height: 76px; padding: 4px 10px; }"
        "filechooser placessidebar row { min-height: 88px; }"
        ".sailfox-picker .dialog-action-area button { min-width: 180px; }",
        -1, NULL);
    gtk_style_context_add_provider_for_screen(gdk_screen_get_default(),
        GTK_STYLE_PROVIDER(picker), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    g_object_unref(picker);
    cover_key = g_quark_from_static_string("sailfox-cover");
    GdkDisplay *display = gdk_display_get_default();
    if (!GDK_IS_WAYLAND_DISPLAY(display))
        return;
    struct wl_display *wayland = gdk_wayland_display_get_wl_display(display);
    const char *pid = g_getenv("SAILFOX_BROWSER_PID");
    if (pid && g_ascii_strtoll(pid, NULL, 10) == getpid())
        monitor_display(wl_display_get_fd(wayland));
    struct wl_registry *registry = wl_display_get_registry(wayland);
    wl_registry_add_listener(registry, &registry_listener, NULL);
    wl_display_roundtrip(wayland);
    wl_registry_destroy(registry);
    if (extension)
        g_unix_signal_add(SIGUSR1, raise_browser, NULL);
}

static void compact_columns(GtkWidget *widget, gpointer data)
{
    if (GTK_IS_SEARCH_ENTRY(widget))
        gtk_entry_set_width_chars(GTK_ENTRY(widget), 12);
    if (GTK_IS_TREE_VIEW(widget)) {
        GtkTreeView *view = GTK_TREE_VIEW(widget);
        // GTK 3.24 file list: Name, Location, Size, Type, Modified.
        if (gtk_tree_view_get_n_columns(view) == 5)
            for (int i = 2; i < 5; ++i)
                gtk_tree_view_column_set_visible(gtk_tree_view_get_column(view, i), FALSE);
    } else if (GTK_IS_CONTAINER(widget)) {
        gtk_container_foreach(GTK_CONTAINER(widget), compact_columns, NULL);
    }
}

static gboolean fit_picker(gpointer data)
{
    GtkWidget *widget = GTK_WIDGET(data);
    if (gtk_widget_get_mapped(widget)) {
        compact_columns(widget, NULL);
        GdkRectangle area;
        GdkMonitor *monitor = gdk_display_get_monitor_at_window(gtk_widget_get_display(widget), gtk_widget_get_window(widget));
        if (monitor) {
            gdk_monitor_get_geometry(monitor, &area);
            gtk_window_resize(GTK_WINDOW(widget), area.width, area.height);
        }
    }
    return G_SOURCE_REMOVE;
}

void gtk_widget_show(GtkWidget *widget)
{
    void (*original)(GtkWidget *) = dlsym(RTLD_NEXT, "gtk_widget_show");
    if (GTK_IS_FILE_CHOOSER_DIALOG(widget)) {
        initialize_cover();
        gtk_style_context_add_class(gtk_widget_get_style_context(widget), "sailfox-picker");
        GdkDisplay *display = gtk_widget_get_display(widget);
        GdkMonitor *monitor = gdk_display_get_monitor(display, 0);
        if (monitor) {
            GdkRectangle area;
            gdk_monitor_get_geometry(monitor, &area);
            if (area.width < area.height) {
                compact_columns(widget, NULL);
                g_idle_add_full(G_PRIORITY_DEFAULT_IDLE, fit_picker, g_object_ref(widget), g_object_unref);
            }
        }
    }
    if (GTK_IS_WINDOW(widget) && gtk_window_get_window_type(GTK_WINDOW(widget)) == GTK_WINDOW_TOPLEVEL
        && !gtk_window_get_transient_for(GTK_WINDOW(widget))) {
        initialize_cover();
        if (extension && !g_object_get_qdata(G_OBJECT(widget), cover_key)) {
            g_object_set_qdata(G_OBJECT(widget), cover_key, GINT_TO_POINTER(1));
            gtk_widget_realize(widget);
            create_cover(widget);
        }
    }
    original(widget);
}
