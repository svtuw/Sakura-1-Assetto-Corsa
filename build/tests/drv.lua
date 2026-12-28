
-- TEST: short full-sequence drive, 20 s from control unlock
local base0, t, n, prev, worst = script.update, 0, 0, '', 1
function script.update(dt)
  if not ph.areControlsLocked then t = t + dt end
  ph.gas, ph.brake, ph.clutch, ph.steer, ph.handbrake = 0, 0, 1, 0, 0
  if t > 0.5 then ph.requestedGearIndex = 2 end
  local phase, v = 'rest', ph.speedKmh
  if t > 1.5 then phase = 'gas'; ph.gas = 1 end
  if t > 9 then phase = 'regen'; ph.gas = 0; ph.clutch = 0 end
  if t > 11 then phase = 'corner'; ph.clutch = 1; ph.gas = v < 30 and 0.8 or 0; ph.steer = math.min(0.4, (t - 11) * 0.08) end
  if t > 17 then phase = 'brake'; ph.gas = 0; ph.steer = 0; ph.brake = 1 end
  base0(dt); n = n + 1
  if t > 0 and (n % 166 == 0 or phase ~= prev) then local o = {}
    for i = 0, 3 do local w = ph.wheels[i]; local p = w.position - ph.position
      o[#o+1] = string.format('[%.3f %.3f %.3f h%.2f L%.0f w%.1f fx%.0f t%.3f]', p:dot(ph.side), p:dot(ph.up), p:dot(ph.look), w.look:dot(ph.look), w.load, w.angularSpeed, w.fx, w.suspensionTravel) end
    ac.log(string.format('SAKTEST %.1f %s g%d v=%.1f lon=%.2f lat=%.2f up=%.2f A=%.1f E=%.0f-%.0f rpm=%.0f %s', t, phase, ph.gear, v, ph.gForces.z, ph.gForces.x, ph.up.y, ac.load('.sakura.amps') or 0, ac.load('.sakura.used') or 0, ac.load('.sakura.regen') or 0, ph.rpm, table.concat(o, ' ')))
  end
  prev = phase
  if t > 20 then t = -1e9; ac.log('SAKTEST 33 end') end
end
