-- UW Solar "Sakura" #86: Mitsuba M2096-D3 hub motor, controller limits, regen and energy metering.
-- Clutch pedal = analog regen (0-100 %), wheel + pedals only. Bindable button = fixed 50 % regen. Gear: 1 = forward, N = off, R = reverse.
-- Needs CSP extended physics ([HEADER] VERSION=extended-2 in car.ini).
if car.isAIControlled or car.isRemote then return nil end

---------------- SETTINGS (edit these to match the real controller) ----------------
local PACK_V        = 129.6   -- V, nominal pack voltage (electrical VDR)
local DRIVE_BATT_A  = 45      -- A, firmware battery current limit (electrical VDR)
local DRIVE_MAX_W   = 5000    -- W, motor maximum (Mitsuba manual)
local MOTOR_MAX_A   = 100     -- A, motor phase limit when driving (ASSUMED, same as regen)
local REGEN_MOTOR_A = 100     -- A, motor current at 100 % regen (manual's example screen)
local REGEN_BATT_A  = 40      -- A, max charge current (manual's example screen)
local REGEN_V_TAPER, REGEN_V_STOP = 137, 140  -- V, regen reduces, then stops
local BUTTON_LEVEL  = 0.5     -- regen fraction while the button is held
local RAMP_S        = 0.25    -- s, time for regen to go 0 -> 100 %
local CLUTCH_DEAD   = 0.05    -- pedal dead zone
local LIGHT_REGEN   = 0.02    -- brake lights come on above this regen fraction
local LIGHT_BRAKE   = 0.01    -- and above this brake pedal fraction
-------------------------------------------------------------------------------------
-- Motor model fitted to the 96 V graph in the Mitsuba manual
local KT, R_LOSS, KE, R_SPEED = 1.10, 0.14, 1.0362, 0.4296
local DRAG0, W0 = 0.72, 93.2

local abs, min, max, sqrt = math.abs, math.min, math.max, math.sqrt
local ph = ac.accessCarPhysics()
local button = ac.ControlButton('uw.sakura/Regen 50%')
local armed = false
local lit = nil
local regen, usedJ, regenJ, distM, storeT = 0, 0, 0, 0, 0

-- largest motor current whose electrical power w*KT*I + R*I^2 stays at or below p
local function currentForPower(p, w)
  local b = w * KT
  return (-b + sqrt(b * b + 4 * R_LOSS * p)) / (2 * R_LOSS)
end

function script.update(dt)
  local dir = ph.gear >= 2 and 1 or (ph.gear == 0 and -1 or 0)   -- CSP: 0 = R, 1 = N, 2 = first
  local wSigned = 0.5 * (ph.wheels[2].angularSpeed + ph.wheels[3].angularSpeed)
  local w, sgn = abs(wSigned), wSigned < 0 and -1 or 1
  local kmh = w * 0.278 * 3.6

  -- regen demand: the stronger of pedal and button
  -- The clutch is a regen pedal only on a wheel + pedal set. On keyboard and gamepad AC reports it as fully pressed all
  -- the time, which would mean constant full regen. Same if no clutch is connected, so wait until it was seen released.
  local hasPedal = ph.inputMethod == ac.InputMethod.Wheel and not car.autoClutch
  if not hasPedal then armed = false elseif ph.clutch > 0.95 then armed = true end
  local pedal = armed and max(0, (1 - ph.clutch - CLUTCH_DEAD) / (1 - CLUTCH_DEAD)) or 0
  local want = max(min(pedal, 1), button:down() and BUTTON_LEVEL or 0)
  local step = dt / RAMP_S
  regen = regen + max(-step, min(step, want - regen))

  -- brake lights: a threshold below zero keeps them on without touching the brakes
  local on = regen > LIGHT_REGEN and dir ~= 0
  if on ~= lit then lit = on; ac.setBrakingLightsThreshold(on and -1 or LIGHT_BRAKE) end

  local amps, torque = 0, 0            -- amps > 0 drives, < 0 regenerates
  if regen > 0.001 and dir ~= 0 then   -- regen wins over throttle
    local fade = max(0, min(1, (kmh - 3) / 5))
    local vk = max(0, min(1, (REGEN_V_STOP - PACK_V) / (REGEN_V_STOP - REGEN_V_TAPER)))
    local i = REGEN_MOTOR_A * regen * fade
    local pMax, b = REGEN_BATT_A * PACK_V * vk, w * KT
    if b * i - R_LOSS * i * i > pMax then
      local d = b * b - 4 * R_LOSS * pMax
      i = d > 0 and (b - sqrt(d)) / (2 * R_LOSS) or i
    end
    if vk == 0 then i = 0 end
    amps = -i
    torque = -sgn * KT * i
  elseif dir ~= 0 and ph.gas > 0 then
    local p = ph.gas * min(DRIVE_BATT_A * PACK_V, DRIVE_MAX_W)
    local fwd = max(0, wSigned * dir)
    local i = min(currentForPower(p, fwd), MOTOR_MAX_A, max(0, (PACK_V - KE * fwd) / R_SPEED))
    amps = i
    torque = dir * KT * i
  end

  local mech = torque * wSigned
  if amps > 0 then mech = max(0, mech) elseif amps < 0 then mech = min(0, mech) end   -- driving never counts as charging
  local power = mech + R_LOSS * amps * amps   -- W at the battery, + = discharge
  if power > 0 then usedJ = usedJ + power * dt else regenJ = regenJ - power * dt end
  distM = distM + abs(ph.speedKmh) / 3.6 * dt

  -- magnetic/bearing drag of the hub motor, always present
  local drag = DRAG0 * sqrt(w / W0) * min(1, w / 2)
  local each = 0.5 * (torque - sgn * drag)
  ac.addElectricTorque(2, each, true)   -- true = replace; without it torque piles up every physics step
  ac.addElectricTorque(3, each, true)
  ac.overrideGasInput(0)               -- AC's own engine never drives the car

  storeT = storeT + dt
  if storeT > 0.03 then
    storeT = 0
    ac.store('.sakura.used', usedJ);  ac.store('.sakura.regen', regenJ)
    ac.store('.sakura.dist', distM);  ac.store('.sakura.power', power)
    ac.store('.sakura.amps', power / PACK_V); ac.store('.sakura.level', regen)
  end
end
