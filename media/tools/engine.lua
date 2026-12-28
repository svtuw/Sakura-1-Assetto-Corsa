ac.log('FILM loaded')
local sim, car = ac.getSim(), ac.getCar(0)
local cam, cur, phase, tm, ready, warm, hz, n = nil, 0, 'wait', 0, false, 0, 0, 0
local function L(...) ac.log('FILM ' .. string.format(...)) end
local len = sim.trackLengthM
function at(s) return ac.trackProgressToWorldCoordinate(s % 1, true) end
function dirAt(s) return (at(s + 4 / len) - at(s - 4 / len)):normalize() end
-- point in the car's own axes: side (+ = car's left), up, forward
-- (x,y,z in the car model's own metres, exactly where the model is drawn)
function rel(c, x, y, z) return c.bodyTransform:transformPoint(vec3(x, y, z)) end
-- same, but steady: follows the car's position and heading, not its roll and pitch
local hd = vec3(0, 0, 1)
function flat(c, x, y, z) local s = vec3(0, 1, 0):cross(hd):normalize(); if s:dot(c.side) < 0 then s = s * -1 end; return c.position + s * x + vec3(0, y, 0) + hd * z end
function ease(u) u = math.saturate(u); return u * u * (3 - 2 * u) end
function mix(a, b, u) return a + (b - a) * u end
local P = sim.windowHeight > sim.windowWidth
function fv(portrait, landscape) return P and portrait or landscape end
-- fixed trackside camera next to the road at distance d (m) from the shot's start
function side(s, d, off, h) local q = (s.s + d / len) % 1; local k = dirAt(q); local w = ac.getTrackAISplineSides(q)   -- off: -1 = right edge of the road, 1 = left edge
  return at(q) + vec3(0, 1, 0):cross(k):normalize() * (off > 0 and w.x * off or w.y * off) + vec3(0, h, 0) end
local shots = {
--SHOTS--
}
local function place(i, s, v, off)
  local d = dirAt(s); local side = vec3(0, 1, 0):cross(d):normalize(); local p = at(s) + side * (off or 0)
  local g = physics.raycastTrack(p + vec3(0, 3, 0), vec3(0, -1, 0), 10); if g and g > 0 then p.y = p.y + 3 - g end
  physics.setCarPosition(i, p, d * -1); return d * (v / 3.6)
end
local vel = {}
function script.windowMain() end
ui.onExclusiveHUD(function() return ready end)
local function step(dt)
  if sim.isInMainMenu then ac.tryToStart(); return end
  if sim.isPaused then ac.tryToPause(false) end      -- the game pauses itself when its window loses focus while loading
  if sim.isPaused or sim.isInMainMenu then return end
  if sim.timeToSessionStart > -1500 then return end      -- wait until the race start is over, so the other cars drive
  warm = warm + dt
  if warm < 2 then return end
  if not ready then ready = true; L('ready allowed=%s len=%.0f cars=%d', tostring(physics.allowed()), len, sim.carsCount); physics.setCarAutopilot(true); ac.setAppsHidden(true); cur = 1; phase = 'set'; tm = -1.5 end
  tm = tm + dt; n = n + 1
  local h = vec3(car.look.x, 0, car.look.z):normalize(); hd = (hd * (1 - math.min(1, dt * 5)) + h * math.min(1, dt * 5)):normalize()
  local s = shots[cur]
  if not s then if phase ~= 'end' and tm > 0.7 then phase = 'end'; if cam then cam:dispose(); cam = nil end; L('end') end; return end
  if phase == 'set' and tm > 0 then

    ac.store('.film.regen', 0); vel = {}
    if not s.go then vel[0] = place(0, s.s, s.v or 50, s.off) end
    if not (s.free and s.go) then for i = 1, sim.carsCount - 1 do local o = s.opp and s.opp[i]; if o then vel[i] = place(i, s.s + o.d / len, o.v, o.off); physics.setAITopSpeed(i, o.top or o.v) ; physics.setAISplineAbsoluteOffset(i, o.off or 0, true) else place(i, s.s + 0.45 + i * 0.004, 0) end end end
    if s.s then hd = dirAt(s.s) end; phase = 'vel'; tm = 0
  elseif phase == 'vel' then
    if tm > 0.25 then for i, v in pairs(vel) do physics.setCarVelocity(i, v); if i > 0 or true then physics.engageGear(i, (i == 0 or ac.getCar(i).gearCount < 4) and 1 or 4) end end; phase = 'pre'; tm = 0; if s.start then s.start() end end
  elseif phase == 'pre' then
    if tm > (s.pre or 1.2) then phase = 'roll'; tm = 0; io.save(MARK .. s.id .. '.txt', 'x'); hz = 0
      L('%s roll v=%.0f look.dir=%.2f spline=%.4f sun=%.0f', s.id, car.speedKmh, car.look:dot(dirAt(car.splinePosition)), car.splinePosition, sim.timeHours * 100 + sim.timeMinutes) end
  elseif phase == 'roll' then
    hz = hz + 1
    if STILLS and s.shot and tm > s.shot and not s.done then s.done = true; ac.makeScreenshot(MARK .. s.id .. '.jpg', ac.ScreenshotFormat.JPG) end
    if tm > s.dur then local o = ''; for i = 1, sim.carsCount - 1 do local c = ac.getCar(i); o = o .. string.format(' [%d %.0fkmh %+.0fm]', i, c.speedKmh, (c.position - car.position):dot(car.look)) end
      L('%s done v=%.0f steer=%.0f gas=%.2f fps=%.0f%s', s.id, car.speedKmh, car.steer, car.gas, hz / tm, o); cur = cur + 1; phase = 'set'; tm = 0 end
  end
  s = shots[cur]; if not s then return end
  if s.cockpit then ac.setCurrentCamera(ac.CameraMode.Cockpit) else ac.setCurrentCamera(ac.CameraMode.Drivable); ac.setCurrentDrivableCamera(ac.DrivableCamera.Chase) end
  cam = cam or ac.grabCamera('film'); if not cam then return end
  local t = phase == 'roll' and tm or 0
  local p, look, fov = s.cam(car, t, t / s.dur, s)
  cam.transform.position:set(p); cam.transform.look:set((look - p):normalize()); cam.transform.up:set(0, 1, 0); cam.fov = fov; cam.ownShare = 1
end
local dead
function script.update(dt)
  if dead then return end
  local ok, e = pcall(step, dt); if not ok then dead = true; L('SCRIPT ERROR %s', tostring(e)); L('end') end
end
