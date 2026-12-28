-- Steering wheel LCD: speed (mph), battery power, battery current, regen and gear. Power values come from data/script.lua.
local W, H = 768, 520
local REFRESH = 0.15       -- s between number updates
local POWER_LAG = 0.90     -- smoothing of power and current (closer to 1 = slower)
local NIGHT = 0.25         -- brightness when headlights would be needed
local FONT = 'Consolas:@System;Weight=Bold'

local sim = ac.getSim()
local timer, power, amps, light = 0, nil, nil, 1
local txt = { spd = '0.0', pack = '--', cur = '--', regen = '--', gear = 'N' }

local function smooth(old, key, dt)
  local new = tonumber(ac.load(key))
  if not new then return nil end
  return old and math.applyLag(old, new, POWER_LAG, dt) or new
end

local function whole(v) return string.format('%d', math.floor(v + 0.5)) end

local function refresh()
  local level = tonumber(ac.load('.sakura.level'))
  txt.spd = string.format('%.1f', math.abs(car.speedKmh) / 1.609344)
  txt.pack = power and whole(math.floor(power / 10 + 0.5) * 10) or '--'
  if amps then
    local a = math.floor(amps * 10 + 0.5) / 10
    txt.cur = string.format('%.1f', a == 0 and 0 or a)
  else
    txt.cur = '--'
  end
  txt.regen = level and whole(level * 100) or '--'
  txt.gear = car.gear < 0 and 'R' or car.gear == 0 and 'N' or 'D'
end

function script.update(dt)
  power = smooth(power, '.sakura.power', dt)
  amps = smooth(amps, '.sakura.amps', dt)
  timer = timer - dt
  if timer <= 0 then timer = REFRESH; refresh() end
  light = math.applyLag(light, sim.lightSuggestion > 0.5 and NIGHT or 1, 0.98, dt)

  local back = rgbm(0.60 * light, 0.80 * light, 0.95 * light, 1)
  local ink = rgbm(0.03 * light, 0.07 * light, 0.16 * light, 1)
  local function text(s, size, x1, y1, x2, y2, align)
    ui.dwriteDrawTextClipped(s, size, vec2(x1, y1), vec2(x2, y2), align or ui.Alignment.Start, ui.Alignment.Center, false, ink)
  end

  ui.drawRectFilled(vec2(0, 0), vec2(W, H), back)
  ui.pushDWriteFont(FONT)
  text('REGEN ' .. txt.regen .. '%', 56, 28, 12, 520, 84)
  text(txt.gear, 72, 640, 8, 740, 88, ui.Alignment.End)
  ui.drawLine(vec2(20, 94), vec2(W - 20, 94), ink, 5)
  text('SPD', 52, 28, 102, 200, 160)
  text(txt.spd, 190, 28, 140, 560, 330, ui.Alignment.End)
  text('mph', 72, 585, 236, 748, 316)
  ui.drawLine(vec2(20, 340), vec2(W - 20, 340), ink, 5)
  ui.drawLine(vec2(410, 340), vec2(410, H - 20), ink, 5)
  text('PACK', 48, 28, 350, 390, 404)
  text(txt.pack .. ' W', 78, 28, 404, 398, 506)
  text('BATT', 48, 434, 350, 748, 404)
  text(txt.cur .. ' A', 78, 434, 404, 756, 506)
  ui.popDWriteFont()
end
