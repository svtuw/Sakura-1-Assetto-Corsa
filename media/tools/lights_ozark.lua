{ id='off', s=0.28, v=60, dur=2, shot=1, cam=function(c,t,u) return flat(c,1.4,1.0,-6), flat(c,0,.6,0), 30 end },
{ id='regen', s=0.28, v=60, dur=2, shot=1, start=function() ac.store('.film.regen',.5) end, cam=function(c,t,u) L('lit=%s brake=%.3f v=%.1f', tostring(c.brakeLightsActive), c.brake, c.speedKmh); return flat(c,1.4,1.0,-6), flat(c,0,.6,0), 30 end },
{ id='off2', s=0.28, v=60, dur=2, shot=1, cam=function(c,t,u) L('lit=%s brake=%.3f v=%.1f', tostring(c.brakeLightsActive), c.brake, c.speedKmh); return flat(c,1.4,1.0,-6), flat(c,0,.6,0), 30 end },
