local config_home = os.getenv("XDG_CONFIG_HOME")
if not config_home or config_home == "" then
    config_home = os.getenv("HOME") .. "/.config"
end
local user_config = config_home .. "/hypr"
package.path = user_config .. "/?.lua;" .. user_config .. "/?/init.lua;" .. package.path

-- Under systemd Hyprland skips its native activation environment import.
hl.on("hyprland.start", function()
    hl.exec_cmd("/usr/bin/uwsm finalize HYPRLAND_INSTANCE_SIGNATURE")
end)

-- Load a full personal config after registering the session readiness hook.
local full_config_path = user_config .. "/hyprland.lua"
local full_config = io.open(full_config_path, "r")
if full_config then
    full_config:close()
    require("hyprland")
    return
end

local function keyboard()
    local result = { kb_layout = "us" }
    local fields = {
        XkbLayout = "kb_layout", XkbModel = "kb_model",
        XkbVariant = "kb_variant", XkbOptions = "kb_options",
    }

    local xorg = io.open("/etc/X11/xorg.conf.d/00-keyboard.conf", "r")
    if xorg then
        for line in xorg:lines() do
            local key, value = line:match('^%s*Option%s+"(%w+)"%s+"([^"]*)"')
            if fields[key] then result[fields[key]] = value end
        end
        xorg:close()
        return result
    end

    local console = io.open("/etc/vconsole.conf", "r")
    if not console then return result end
    local keymap
    for line in console:lines() do
        keymap = line:match('^%s*KEYMAP%s*=%s*["\']?([%w_.-]+)')
        if keymap then break end
    end
    console:close()
    if not keymap then return result end

    local mapping = io.open("/usr/share/systemd/kbd-model-map", "r")
    if not mapping then return result end
    for line in mapping:lines() do
        local name, layout, model, variant, options = line:match(
            "^%s*([%w_.-]+)%s+(%S+)%s+(%S+)%s+(%S+)%s+(%S+)"
        )
        if name == keymap then
            result.kb_layout = layout
            if model ~= "-" then result.kb_model = model end
            if variant ~= "-" then result.kb_variant = variant end
            if options ~= "-" then
                result.kb_options = options:gsub("terminate:ctrl_alt_bksp,?", "")
            end
            break
        end
    end
    mapping:close()
    return result
end

hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

hl.config({
    general = {
        gaps_in = 4,
        gaps_out = 10,
        border_size = 2,
        col = {
            active_border = "rgba(95afdfff)",
            inactive_border = "rgba(454b58ff)",
        },
        resize_on_border = true,
        layout = "dwindle",
    },
    decoration = {
        rounding = 8,
        blur = { enabled = true, size = 4, passes = 1 },
    },
    animations = { enabled = true },
    input = keyboard(),
    misc = {
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
    },
})

local function launch(binding, command, options)
    hl.bind(binding, hl.dsp.exec_cmd(command), options)
end

launch("SUPER + Return", "uwsm app -- alacritty")
launch("SUPER + E", "uwsm app -- cosmic-files")
launch("SUPER + SHIFT + E", "uwsm app -- cosmic-edit")
launch("SUPER + Y", "uwsm app -- alacritty -e yazi")
launch("SUPER + R", "uwsm app -- fuzzel")
hl.bind("SUPER + L", hl.dsp.global("caelestia:lock"))
launch("SUPER + SHIFT + M", "uwsm stop")
hl.bind("SUPER + SPACE", hl.dsp.global("caelestia:launcher"))
hl.bind("SUPER + Escape", hl.dsp.global("caelestia:session"))
hl.bind("SUPER + Q", hl.dsp.window.close())
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ mode = "fullscreen" }))
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })

for _, direction in ipairs({ "left", "right", "up", "down" }) do
    hl.bind("SUPER + " .. direction, hl.dsp.focus({ direction = direction }))
end

for workspace = 1, 9 do
    hl.bind("SUPER + " .. workspace, hl.dsp.focus({ workspace = workspace }))
    hl.bind("SUPER + SHIFT + " .. workspace, hl.dsp.window.move({ workspace = workspace }))
end

local repeating = { locked = true, repeating = true }
launch("XF86AudioRaiseVolume", "wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+", repeating)
launch("XF86AudioLowerVolume", "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-", repeating)
launch("XF86AudioMute", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle", { locked = true })
launch("XF86MonBrightnessUp", "brightnessctl set 5%+", repeating)
launch("XF86MonBrightnessDown", "brightnessctl set 5%-", repeating)

-- Keeps distro updates visible while giving users the last word on individual settings.
local overrides_path = user_config .. "/local.lua"
local overrides = io.open(overrides_path, "r")
if overrides then
    overrides:close()
    require("local")
end
