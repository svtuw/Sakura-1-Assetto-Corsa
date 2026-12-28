
-- TEST: roll slowly and apply half then full steering to the same side
local base0, t, n = script.update, 0, 0
function script.update(dt)
  if not ph.areControlsLocked then t = t + dt end
  ph.gas, ph.brake, ph.clutch, ph.steer, ph.handbrake = 0, 0, 1, 0, 0
  if t > 0.3 then ph.requestedGearIndex = 2 end
  if t > 0.8 then ph.gas = 0.6 end
  if t > 3 then ph.steer = 0.5 end
  if t > 5 then ph.steer = 1 end
  base0(dt); n = n + 1
  if t > 0 and n % 166 == 0 then local a = {}
    for i = 0, 1 do local l = ph.wheels[i].look; a[i+1] = math.deg(math.atan2(l:dot(ph.side), l:dot(ph.look))) end
    ac.log(string.format('SAKTEST %.1f steer=%.2f v=%.1f toe L %.1f R %.1f yawrate=%.3f latg=%.2f loads %.0f %.0f %.0f %.0f', t, ph.steer, ph.speedKmh, a[1], a[2], ph.localAngularVelocity.y, ph.gForces.x, ph.wheels[0].load, ph.wheels[1].load, ph.wheels[2].load, ph.wheels[3].load))
  end
  if t > 8 then t = -1e9; ac.log('SAKTEST 33 end') end
end
