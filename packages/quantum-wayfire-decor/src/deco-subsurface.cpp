#include "wayfire/geometry.hpp"
#include "wayfire/scene-input.hpp"
#include "wayfire/scene-operations.hpp"
#include "wayfire/scene-render.hpp"
#include "wayfire/scene.hpp"
#include "wayfire/signal-provider.hpp"
#include "wayfire/toplevel.hpp"
#include <memory>
#define GLM_FORCE_RADIANS
#include <glm/gtc/matrix_transform.hpp>

#include <linux/input-event-codes.h>

#include <wayfire/nonstd/wlroots.hpp>
#include <wayfire/output.hpp>
#include <wayfire/opengl.hpp>
#include <wayfire/core.hpp>
#include <wayfire/view-transform.hpp>
#include <wayfire/signal-definitions.hpp>
#include <wayfire/toplevel-view.hpp>
#include "deco-subsurface.hpp"
#include "deco-layout.hpp"
#include "deco-theme.hpp"
#include <wayfire/window-manager.hpp>
#include <wayfire/util.hpp>
extern "C" {
#include <wlr/util/edges.h>
#include <wlr/xcursor.h>
}
#include <algorithm>

#include <wayfire/plugins/common/cairo-util.hpp>

#include <cairo.h>

class simple_decoration_node_t : public wf::scene::node_t, public wf::pointer_interaction_t,
    public wf::touch_interaction_t
{
    std::weak_ptr<wf::toplevel_view_interface_t> _view;
    wf::signal::connection_t<wf::view_title_changed_signal> title_set =
        [=] (wf::view_title_changed_signal *ev)
    {
        if (auto view = _view.lock())
        {
            view->damage();
        }
    };

    void update_title(int width, int height, double scale)
    {
        if (auto view = _view.lock())
        {
            wf::dimensions_t target_size = {
                static_cast<int32_t>(width * scale),
                static_cast<int32_t>(height * scale)
            };

            const std::string style = theme.text_style_key();
            if ((title_texture.tex.get_size() != target_size) ||
                (title_texture.current_text != view->get_title()) ||
                (title_texture.current_style != style))
            {
                auto surface = theme.render_text(view->get_title(), target_size.width, target_size.height);
                title_texture.tex = wf::owned_texture_t{surface};
                cairo_surface_destroy(surface);
                title_texture.current_text  = view->get_title();
                title_texture.current_style = style;
            }
        }
    }

    struct
    {
        wf::owned_texture_t tex;
        std::string current_text  = "";
        std::string current_style = "";
    } title_texture;

  public:
    wf::decor::decoration_theme_t theme;
    wf::decor::decoration_layout_t layout;
    wf::regionf_t cached_region;

    wf::dimensions_t size;

    int current_thickness;
    int current_titlebar;

    simple_decoration_node_t(wayfire_toplevel_view view) :
        node_t(false),
        theme{},
        layout{theme, [=] (wf::geometry_t box)
        {
            wf::scene::damage_node(shared_from_this(), box + get_offset());
        }}
    {
        this->_view = view->weak_from_this();
        view->connect(&title_set);
        if (view->parent)
        {
            theme.set_buttons(wf::decor::button_type_t(wf::decor::BUTTON_TOGGLE_MAXIMIZE |
                wf::decor::BUTTON_CLOSE));
        } else
        {
            theme.set_buttons(wf::decor::button_type_t(wf::decor::BUTTON_MINIMIZE |
                wf::decor::BUTTON_TOGGLE_MAXIMIZE | wf::decor::BUTTON_CLOSE));
        }

        // make sure to hide frame if the view is fullscreen
        update_decoration_size();
    }

    wf::pointf_t get_offset()
    {
        return {(double)-current_thickness, (double)-current_titlebar};
    }

    void render(const wf::scene::render_instruction_t& data)
    {
        auto origin = get_offset();
        /* Clear background */
        wf::geometry_t geometry{origin.x, origin.y,
            (double)size.width, (double)size.height};

        bool activated = false;
        if (auto view = _view.lock())
        {
            activated = view->activated;
        }

        theme.render_background(data, geometry, activated);

        /* Draw title & buttons */
        auto renderables = layout.get_renderable_areas();
        for (auto item : renderables)
        {
            if (item->get_type() == wf::decor::DECORATION_AREA_TITLE)
            {
                wf::geometry_t title_geometry = item->get_geometry() + origin;
                update_title(title_geometry.width, title_geometry.height, data.target.scale);
                if (title_texture.tex.get_texture() != NULL)
                {
                    data.pass->add_texture(title_texture.tex.get_texture(), data.target,
                        title_geometry, data.damage);
                }
            } else // button
            {
                item->as_button().render(data, item->get_geometry() + origin);
            }
        }
    }

    std::optional<wf::scene::input_node_t> find_node_at(const wf::pointf_t& at) override
    {
        if (auto view = _view.lock())
        {
            wf::pointf_t local = at - get_offset();
            if (cached_region.contains_pointf(local) && view->is_mapped())
            {
                return wf::scene::input_node_t{
                    .node = this,
                    .local_coords = local,
                };
            }
        }

        return {};
    }

    pointer_interaction_t& pointer_interaction() override
    {
        return *this;
    }

    touch_interaction_t& touch_interaction() override
    {
        return *this;
    }

    class decoration_render_instance_t : public wf::scene::render_instance_t
    {
        std::shared_ptr<simple_decoration_node_t> self;
        wf::scene::damage_callback push_damage;

        wf::signal::connection_t<wf::scene::node_damage_signal> on_surface_damage =
            [=] (wf::scene::node_damage_signal *data)
        {
            push_damage(data->region);
        };

      public:
        decoration_render_instance_t(simple_decoration_node_t *self, wf::scene::damage_callback push_damage)
        {
            this->self = std::dynamic_pointer_cast<simple_decoration_node_t>(self->shared_from_this());
            this->push_damage = push_damage;
            self->connect(&on_surface_damage);
        }

        void schedule_instructions(std::vector<wf::scene::render_instruction_t>& instructions,
            const wf::render_target_t& target, wf::regionf_t& damage) override
        {
            auto our_region = self->get_bounding_box();
            wf::regionf_t our_damage = damage & our_region;
            if (!our_damage.empty())
            {
                instructions.push_back(wf::scene::render_instruction_t{
                    .instance = this,
                    .target   = target,
                    .damage   = std::move(our_damage),
                });
            }
        }

        void render(const wf::scene::render_instruction_t& data) override
        {
            self->render(data);
        }
    };

    void gen_render_instances(std::vector<wf::scene::render_instance_uptr>& instances,
        wf::scene::damage_callback push_damage, wf::output_t *output = nullptr) override
    {
        instances.push_back(std::make_unique<decoration_render_instance_t>(this, push_damage));
    }

    wf::geometry_t get_bounding_box() override
    {
        return wf::construct_box(get_offset(), size);
    }

    /* wf::compositor_surface_t implementation */
    void handle_pointer_enter(wf::pointf_t point) override
    {
        point -= get_offset();
        layout.handle_motion(point.x, point.y);
    }

    void handle_pointer_leave() override
    {
        layout.handle_focus_lost();
    }

    void handle_pointer_motion(wf::pointf_t to, uint32_t) override
    {
        to -= get_offset();
        handle_action(layout.handle_motion(to.x, to.y));
    }

    void handle_pointer_button(const wlr_pointer_button_event& ev) override
    {
        handle_action(layout.handle_press_event(ev.state == WL_POINTER_BUTTON_STATE_PRESSED, ev.button));
    }

    void toogle_maximize_all_edges(std::shared_ptr<wf::toplevel_view_interface_t> view,
        uint32_t edges_to_switch)
    {
        uint32_t current_edges = view->pending_tiled_edges();
        if ((current_edges & edges_to_switch) == edges_to_switch)
        {
            return wf::get_core().default_wm->tile_request(view, 0);
        } else
        {
            return wf::get_core().default_wm->tile_request(view, edges_to_switch);
        }
    }

    void toogle_maximize_edges(std::shared_ptr<wf::toplevel_view_interface_t> view, uint32_t edges_to_switch)
    {
        uint32_t current_edges = view->pending_tiled_edges();
        if (current_edges & edges_to_switch)
        {
            return wf::get_core().default_wm->tile_request(view, current_edges & ~edges_to_switch);
        } else
        {
            return wf::get_core().default_wm->tile_request(view, current_edges | edges_to_switch);
        }
    }

    void handle_action(wf::decor::decoration_layout_t::action_response_t action)
    {
        if (auto view = _view.lock())
        {
            switch (action.action)
            {
              case wf::decor::DECORATION_ACTION_MOVE:
                return wf::get_core().default_wm->move_request(view);

              case wf::decor::DECORATION_ACTION_RESIZE:
                return wf::get_core().default_wm->resize_request(view, action.edges);

              case wf::decor::DECORATION_ACTION_CLOSE:
                return view->close();

              case wf::decor::DECORATION_ACTION_TOGGLE_MAXIMIZE:
                return toogle_maximize_all_edges(view, wf::TILED_EDGES_ALL);

              case wf::decor::DECORATION_ACTION_TOGGLE_MAXIMIZE_VERTICAL:
                return toogle_maximize_edges(view, WLR_EDGE_TOP | WLR_EDGE_BOTTOM);

              case wf::decor::DECORATION_ACTION_TOGGLE_MAXIMIZE_HORIZONTAL:
                return toogle_maximize_edges(view, WLR_EDGE_LEFT | WLR_EDGE_RIGHT);

              case wf::decor::DECORATION_ACTION_MINIMIZE:
                return wf::get_core().default_wm->minimize_request(view, true);
                break;

              default:
                break;
            }
        }
    }

    void handle_touch_down(uint32_t time_ms, int finger_id, wf::pointf_t position) override
    {
        handle_touch_motion(time_ms, finger_id, position);
        handle_action(layout.handle_press_event());
    }

    void handle_touch_up(uint32_t time_ms, int finger_id, wf::pointf_t lift_off_position) override
    {
        handle_action(layout.handle_press_event(false));
        layout.handle_focus_lost();
    }

    void handle_touch_motion(uint32_t time_ms, int finger_id, wf::pointf_t position) override
    {
        position -= get_offset();
        handle_action(layout.handle_motion(position.x, position.y));
    }

    void resize(wf::dimensions_t dims)
    {
        if (auto view = _view.lock())
        {
            view->damage();
            size = dims;
            layout.resize(size.width, size.height);
            if (!view->toplevel()->current().fullscreen)
            {
                this->cached_region = layout.calculate_region();
            }

            view->damage();
        }
    }

    void update_decoration_size()
    {
        bool fullscreen = _view.lock()->toplevel()->current().fullscreen;
        if (fullscreen)
        {
            current_thickness = 0;
            current_titlebar  = 0;
            this->cached_region.clear();
        } else
        {
            current_thickness = theme.get_border_size();
            current_titlebar  =
                theme.get_title_height() + theme.get_border_size();
            this->cached_region = layout.calculate_region();
        }
    }
};

// Agarre invisible de 8 px en los bordes y esquinas de la ventana (estilo Windows).
// Va como nodo de entrada DELANTE del contenido para que funcione en cualquier ventana
// decorada por Wayfire (Wayland, XWayland y las apps de Waydroid/APK en multi-ventana),
// sin engordar el borde visible de 1 px.
class resize_grab_node_t : public wf::scene::node_t, public wf::pointer_interaction_t
{
    std::weak_ptr<wf::toplevel_view_interface_t> _view;
    std::weak_ptr<simple_decoration_node_t> _deco;
    wf::option_wrapper_t<int> resize_edge{"quantum-decor/resize_edge"};
    wf::pointf_t last_local{-1.0, -1.0};
    uint32_t last_edges = 0;

    wf::pointf_t get_offset() const
    {
        if (auto deco = _deco.lock())
        {
            return {-(double)deco->current_thickness, -(double)deco->current_titlebar};
        }
        return {0.0, 0.0};
    }

    bool active() const
    {
        auto view = _view.lock();
        if (!view || !view->is_mapped())
        {
            return false;
        }
        auto deco = _deco.lock();
        if (!deco || deco->current_titlebar <= 0 || deco->current_thickness <= 0)
        {
            return false;
        }
        const auto &state = view->toplevel()->current();
        // En pantalla completa o maximizada/mosaico no se agarra el borde: manda el contenido.
        return !state.fullscreen && (state.tiled_edges == 0);
    }

    uint32_t edges_at(wf::pointf_t local) const
    {
        auto view = _view.lock();
        if (!view)
        {
            return 0;
        }
        const int grip = std::max(1, (int)resize_edge);
        const auto geo = view->get_geometry();
        if ((local.x < 0) || (local.y < 0) || (local.x >= geo.width) || (local.y >= geo.height))
        {
            return 0;
        }
        auto deco = _deco.lock();
        const double titlebar = deco ? (double)deco->current_titlebar : 0.0;
        // En la barra de título solo se agarra el borde superior (y las esquinas): así los
        // botones de ventana (cerrar, maximizar, minimizar) siguen recibiendo sus clics.
        const bool in_titlebar = (titlebar > 0.0) && (local.y < titlebar);
        const bool near_top = local.y < grip;
        uint32_t edges = 0;
        if (!in_titlebar || near_top)
        {
            if (local.x < grip) edges |= WLR_EDGE_LEFT;
            if (local.x >= geo.width - grip) edges |= WLR_EDGE_RIGHT;
        }
        if (near_top) edges |= WLR_EDGE_TOP;
        if (local.y >= geo.height - grip) edges |= WLR_EDGE_BOTTOM;
        return edges;
    }

    void update_cursor(uint32_t edges)
    {
        if (edges)
        {
            wf::get_core().set_cursor(wlr_xcursor_get_resize_name((wlr_edges)edges));
        }
        else
        {
            wf::get_core().set_cursor("default");
        }
    }

  public:
    resize_grab_node_t(wayfire_toplevel_view view, std::shared_ptr<simple_decoration_node_t> deco) :
        node_t(false), _deco(deco)
    {
        this->_view = view->weak_from_this();
    }

    wf::pointer_interaction_t& pointer_interaction() override
    {
        return *this;
    }

    std::optional<wf::scene::input_node_t> find_node_at(const wf::pointf_t& at) override
    {
        if (!active())
        {
            return {};
        }
        const wf::pointf_t local = at - get_offset();
        if (edges_at(local) == 0)
        {
            return {};
        }
        // Wayfire pasa a pointer_interaction() las coordenadas locales del nodo
        // (to_local por defecto = coordenadas del padre); nuestro nodo no tiene
        // transformación propia, así que devolvemos 'at' y restamos el offset en
        // handle_pointer_enter/motion.
        return wf::scene::input_node_t{.node = this, .local_coords = at};
    }

    wf::geometry_t get_bounding_box() override
    {
        auto view = _view.lock();
        if (!view)
        {
            return {0.0, 0.0, 0.0, 0.0};
        }
        const auto off = get_offset();
        const auto geo = view->get_geometry();
        return {(double)off.x, (double)off.y, (double)geo.width, (double)geo.height};
    }

    std::string stringify() const override
    {
        return "quantum-resize-grab";
    }

    void handle_pointer_enter(wf::pointf_t position) override
    {
        last_local = position - get_offset();
        last_edges = edges_at(last_local);
        update_cursor(last_edges);
    }

    void handle_pointer_motion(wf::pointf_t position, uint32_t) override
    {
        last_local = position - get_offset();
        last_edges = edges_at(last_local);
        update_cursor(last_edges);
    }

    void handle_pointer_leave() override
    {
        if (last_edges)
        {
            update_cursor(0);
        }
        last_edges = 0;
    }

    void handle_pointer_button(const wlr_pointer_button_event& event) override
    {
        if (event.state != WL_POINTER_BUTTON_STATE_PRESSED || event.button != BTN_LEFT)
        {
            return;
        }
        auto view = _view.lock();
        if (!view)
        {
            return;
        }
        uint32_t edges = last_edges ? last_edges : edges_at(last_local);
        if (edges)
        {
            wf::get_core().default_wm->resize_request(view, edges);
        }
    }
};

wf::simple_decorator_t::simple_decorator_t(wayfire_toplevel_view view)
{
    this->view = view;
    deco = std::make_shared<simple_decoration_node_t>(view);
    deco->resize(wf::dimensions(view->get_pending_geometry()));
    auto root = view->get_surface_root_node();
    wf::scene::add_back(root, deco);
    resize_grab = std::make_shared<resize_grab_node_t>(view, deco);
    wf::scene::add_front(root, resize_grab);

    view->connect(&on_view_activated);
    view->connect(&on_view_geometry_changed);
    view->connect(&on_view_fullscreen);

    on_view_activated = [this] (auto)
    {
        wf::scene::damage_node(deco, deco->get_bounding_box());
    };

    on_view_geometry_changed = [this] (auto)
    {
        deco->resize(wf::dimensions(this->view->get_geometry()));
    };

    on_view_fullscreen = [this] (auto)
    {
        deco->update_decoration_size();
        if (!this->view->toplevel()->current().fullscreen)
        {
            deco->resize(wf::dimensions(this->view->get_geometry()));
        }
    };
}

wf::simple_decorator_t::~simple_decorator_t()
{
    if (resize_grab)
    {
        wf::scene::remove_child(resize_grab);
    }
    wf::scene::remove_child(deco);
}

wf::decoration_margins_t wf::simple_decorator_t::get_margins(const wf::toplevel_state_t& state)
{
    if (state.fullscreen)
    {
        return {0, 0, 0, 0};
    }

    const int thickness = deco->theme.get_border_size();
    const int titlebar  = deco->theme.get_title_height() + deco->theme.get_border_size();
    return wf::decoration_margins_t{
        .left   = (double)thickness,
        .right  = (double)thickness,
        .bottom = (double)thickness,
        .top    = (double)titlebar,
    };
}
