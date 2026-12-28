-- Backup camera monitor: rear camera image, mirrored left-right so it reads like a rear-view mirror.
local SIZE = vec2(640, 480)
local NIGHT = 0.5          -- brightness when headlights would be needed
local sim = ac.getSim()
local light = 1

function script.update(dt)
  light = math.applyLag(light, sim.lightSuggestion > 0.5 and NIGHT or 1, 0.98, dt)
  ui.drawRectFilled(vec2(0, 0), SIZE, rgbm(0, 0, 0, 1))
  ui.drawImage('dynamic::sakura_rear_post', vec2(0, 0), SIZE, rgbm(light, light, light, 1), vec2(1, 0), vec2(0, 1))
end
