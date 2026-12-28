
-- TEST: physics-rate trace from spawn
local base0, n = script.update, 0
local function s(v) return string.format('%.3f,%.3f,%.3f', v:dot(ph.side), v:dot(ph.up), v:dot(ph.look)) end
function script.update(dt)
  n = n + 1
  if n <= 40 or (n <= 400 and n % 10 == 0) or n % 333 == 0 then
    local o = {}
    for i = 0, 3 do local w = ph.wheels[i]
      o[#o+1] = string.format('[%d p=%s h=%.2f up=%.2f L=%.0f w=%.1f tr=%.3f]', i, s(w.position - ph.position), w.look:dot(ph.look), w.up:dot(ph.up), w.load, w.angularSpeed, w.suspensionTravel)
    end
    ac.log(string.format('SAKTEST n=%d dt=%.4f y=%.3f v=%.1f up=%.2f st=%.2f lk=%s g=%d cl=%.1f br=%.1f %s', n, dt, ph.position.y, ph.speedKmh, ph.up.y, ph.steer, tostring(ph.areControlsLocked), ph.gear, ph.clutch, ph.brake, table.concat(o, ' ')))
  end
  base0(dt)
  if n == 333 * 12 then ac.log('SAKTEST 33 end') end
end
