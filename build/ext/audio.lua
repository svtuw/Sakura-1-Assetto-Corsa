-- UW Solar "Sakura" #86: electric motor whirr and road noise. Loops come from make_sound.py, in the "sound" folder next to this file.

---------------- SETTINGS ----------------
local MASTER       = 1.0    -- everything below
local MOTOR        = 0.55   -- motor whirr
local ROAD_LOW     = 1.0    -- boomy rumble of the undamped carbon shell
local ROAD_HIGH    = 0.6    -- asphalt hiss and grit
local RATTLE       = 0.35   -- loose panels
local INSIDE       = 1.0    -- multiplier in the cockpit
local OUTSIDE      = 0.45   -- multiplier outside the car
local MOTOR_COAST  = 0.18   -- share of the motor sound left with no drive or regen
local FULL_POWER   = 5000   -- W at the battery that counts as full load
local ROAD_FULL    = 90     -- km/h where road noise reaches full volume
local OFFROAD_GAIN = 1.6    -- road noise on dirt or grass
------------------------------------------
local REF_KMH, WHEEL_R = 32, 0.278   -- must match make_sound.py
local min, max, abs = math.min, math.max, math.abs
local function sat(x) return max(0, min(1, x)) end

local events = {}
local function add(name, pos, near)
  local e = ac.AudioEvent.fromFile({ filename = 'sound/' .. name .. '.wav', use3D = true, loop = true, minDistance = near, maxDistance = 150, dopplerEffect = 0 }, false)
  e.cameraInteriorMultiplier, e.cameraExteriorMultiplier, e.cameraTrackMultiplier = INSIDE, OUTSIDE, OUTSIDE
  e:setPosition(pos)   -- relative to the car
  e.volume = 0
  events[#events + 1] = e
  return e
end
local motor  = add('motor_whir', vec3(0, 0.3, -1.64), 3.5)
local low    = add('road_low',   vec3(0, 0.2, 0.9), 3)
local high   = add('road_high',  vec3(0, 0.1, 1.2), 3)
local rattle = add('rattle',     vec3(0, 0.5, 0.2), 2)

local load, ground, dirt = 0, 0, 0   -- smoothed

local function set(e, volume, pitch)
  if not e:isValid() then return end   -- still loading
  volume = volume * MASTER
  e.volume = volume
  if pitch then e.pitch = pitch end
  e:resumeIf(volume > 0.002)
end

function script.update(dt)
  if sim.isPaused or sim.isInMainMenu or not car.isActive then
    for i = 1, #events do if events[i]:isValid() then events[i]:resumeIf(false) end end
    return
  end

  -- the motor turns with the rear wheel (two half-wheels in the game)
  local wheels, replay = car.wheels, sim.isReplayActive
  local motorKmh = 0.5 * abs(wheels[2].angularSpeed + wheels[3].angularSpeed) * WHEEL_R * 3.6
  local kmh = abs(car.speedKmh)

  -- load: battery power from script.lua, throttle where that is not available (replays, other cars)
  local want
  local power = car.index == 0 and not replay and tonumber(ac.load('.sakura.power')) or nil
  if power then
    want = max(abs(power) / FULL_POWER, 0.6 * (tonumber(ac.load('.sakura.level')) or 0) * sat(motorKmh / 15))
  else
    want = car.gas
  end

  -- share of the wheels on the road and on loose ground; tyre load is not recorded in replays
  local g, d = 0, 0
  for i = 0, 3 do
    local w = wheels[i]
    if replay or w.load > 5 then
      g = g + 0.25
      if w.surfaceDirt > 0 or not w.surfaceValidTrack then d = d + 0.25 end
    end
  end
  local k = 1 - math.exp(-dt / 0.08)
  load, ground, dirt = load + (sat(want) - load) * k, ground + (g - ground) * k, dirt + (d - dirt) * k

  local whirr = sat((motorKmh - 0.5) / 12) * (0.55 + 0.45 * sat(motorKmh / 70))
  set(motor, MOTOR * whirr * (MOTOR_COAST + (1 - MOTOR_COAST) * load ^ 0.6), max(0.05, min(4, motorKmh / REF_KMH)))

  local n = sat(kmh / ROAD_FULL)
  local rolling = kmh < 0.5 and 0 or ground
  local loose = 1 + (OFFROAD_GAIN - 1) * dirt
  set(low, ROAD_LOW * rolling * loose * n ^ 0.8, 0.8 + 0.4 * n)
  set(high, ROAD_HIGH * rolling * loose * n ^ 1.3, 0.75 + 0.5 * n)
  set(rattle, RATTLE * rolling * (0.35 + 0.65 * dirt) * loose * n ^ 0.7, 0.9 + 0.2 * n)
end
