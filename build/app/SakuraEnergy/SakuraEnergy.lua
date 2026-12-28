-- Shows live energy use and scores each lap. Laps are appended to Documents/Assetto Corsa/out/sakura_energy.csv
local cfg = ac.storage{ target = 480, ref = 20, driver = '' }
local button = ac.ControlButton('uw.sakura/Regen 50%')
local car = ac.getCar(0)
local csv = ac.getFolder(ac.FolderID.ACDocuments) .. '/out/sakura_energy.csv'
local start, last, best = nil, nil, nil

local function read()
  return { used = tonumber(ac.load('.sakura.used')) or 0, regen = tonumber(ac.load('.sakura.regen')) or 0,
    dist = tonumber(ac.load('.sakura.dist')) or 0 }
end
local function delta(a, b)
  local d = { used = (b.used - a.used) / 3600, regen = (b.regen - a.regen) / 3600, km = (b.dist - a.dist) / 1000 }
  d.net = d.used - d.regen
  d.whkm = d.km > 0.02 and d.net / d.km or 0
  return d
end
-- 100 = exactly the reference Wh/km at or under the target time; every 1 % over the target time costs 2 points
local function score(d, sec)
  if d.whkm <= 0 then return 0 end
  return math.max(0, math.min(200, 100 * cfg.ref / d.whkm) - math.max(0, sec / cfg.target - 1) * 200)
end
local function clean(s) return (tostring(s):gsub('[,\r\n]', ' ')) end

ac.onLapCompleted(0, function(_, ms, valid, cuts)
  local now = read()
  if start then
    local d = delta(start, now)
    d.time, d.valid = ms, valid and cuts == 0
    d.score = score(d, ms / 1000)
    last = d
    if d.valid and (not best or d.score > best.score) then best = d end
    local new = not io.fileExists(csv)
    local f = io.open(csv, 'a')
    if f then
      if new then f:write('date,driver,track,lap_s,valid,km,used_wh,regen_wh,net_wh,wh_per_km,score\n') end
      f:write(string.format('%s,%s,%s,%.3f,%s,%.3f,%.2f,%.2f,%.2f,%.2f,%.1f\n', os.date('%Y-%m-%d %H:%M:%S'),
        clean(cfg.driver ~= '' and cfg.driver or ac.getDriverName(0)), ac.getTrackID(), ms / 1000, tostring(d.valid),
        d.km, d.used, d.regen, d.net, d.whkm, d.score))
      f:close()
    end
  end
  start = now
end)

function script.windowMain(dt)
  if ac.load('.sakura.power') == nil then ui.text('Drive the UW Solar Sakura to use this app.') return end
  local now = read()
  if not start or now.used < start.used or now.dist < start.dist then start = now end
  local p, a = tonumber(ac.load('.sakura.power')) or 0, tonumber(ac.load('.sakura.amps')) or 0
  ui.pushFont(ui.Font.Title)
  ui.text(string.format('%.0f km/h   %.0f W', car.speedKmh, p))
  ui.popFont()
  ui.text(string.format('Battery %.1f A   Regen %.0f %%', a, (tonumber(ac.load('.sakura.level')) or 0) * 100))
  ui.separator()
  local d = delta(start, now)
  ui.text(string.format('This lap: %.1f Wh used, %.1f Wh regen', d.used, d.regen))
  ui.text(string.format('Net %.1f Wh, %.1f Wh/km', d.net, d.whkm))
  if last then ui.text(string.format('Last: %s  %.1f Wh/km  score %.0f%s', ac.lapTimeToString(last.time), last.whkm, last.score, last.valid and '' or ' (invalid)')) end
  if best then ui.text(string.format('Best: %s  %.1f Wh/km  score %.0f', ac.lapTimeToString(best.time), best.whkm, best.score)) end
  ui.separator()
  cfg.driver = ui.inputText('Driver', cfg.driver)
  cfg.target = ui.slider('##t', cfg.target, 240, 900, 'Target lap: %.0f s')
  cfg.ref = ui.slider('##r', cfg.ref, 5, 60, 'Reference: %.0f Wh/km')
  ui.text('50 % regen button:')
  ui.sameLine()
  button:control(vec2(140, 0))
end
