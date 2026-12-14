--!nocheck
-- Roblox trailer director: runs on the CLIENT of a Studio playtest (execute_luau, datamodel_type "Client").
-- Everything it makes lives in workspace.__TRAILER and _G.TR; stopping the playtest removes all of it.
-- Usage:
--   1. run this file once (setup)
--   2. define _G.TR.SHOTS = function(t) ... end   (pure function of time t, seconds; see SKILL.md)
--   3. _G.TR.preview(t) + screen_capture to check a moment
--   4. record segments with _G.TR.arm(start) / video_capture start / _G.TR.seg(start, stop) / video_capture stop
--   5. _G.TR.dumpLabels(f0, f1, step) for labels drawn in post
local RS = game:GetService("RunService")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local StarterGui = game:GetService("StarterGui")
local plr = Players.LocalPlayer
local cam = workspace.CurrentCamera
local V = Vector3.new

local T = {}
_G.TR = T
T.TOTAL = 42          -- trailer length in seconds
T.speed = 0.3         -- slow-motion factor while recording (Studio renders ~15 fps; 0.3 gives ~33 samples per trailer second)
T.clock = 14.2        -- Lighting.ClockTime lock (nil = leave the game's day/night alone)
T.EV = {}             -- one-shot events {time, function}; fire only while playing (particles, flashes in world)
T.LAB = {}            -- labels recorded during an update: {key, text, pos, s, a}
T.hideList = {}
T.mode = "preview"; T.pt = 0

-- easing helpers
T.f = {}
function T.f.clamp(x, a, b) return math.max(a, math.min(b, x)) end
function T.f.u(t, a, b) return T.f.clamp((t - a) / (b - a), 0, 1) end      -- 0..1 progress of t through [a,b]
function T.f.eio(u) return u * u * (3 - 2 * u) end                          -- ease in-out
function T.f.backOut(u) local s = 1.70158; u -= 1; return u * u * ((s + 1) * u + s) + 1 end
function T.f.lerp(a, b, u) return a + (b - a) * u end

local F = workspace:FindFirstChild("__TRAILER") or Instance.new("Folder")
F.Name = "__TRAILER"; F.Parent = workspace
T.folder = F

-- full-screen magenta frame = sync marker for the capture (sync.py finds where it ends)
local pg = plr:WaitForChild("PlayerGui")
local ui = pg:FindFirstChild("__TRAILER_UI") or Instance.new("ScreenGui")
ui.Name = "__TRAILER_UI"; ui.IgnoreGuiInset = true; ui.DisplayOrder = 1000000; ui.ResetOnSpawn = false; ui.Parent = pg
local sync = ui:FindFirstChild("Sync") or Instance.new("Frame")
sync.Name = "Sync"; sync.Size = UDim2.fromScale(1, 1); sync.BorderSizePixel = 0
sync.BackgroundColor3 = Color3.fromRGB(255, 0, 255); sync.Visible = false; sync.Parent = ui

-- hide game HUD (restored by T.cleanup)
T._hud = {}
for _, g in pg:GetChildren() do
	if g:IsA("ScreenGui") and g ~= ui and g.Enabled then g.Enabled = false; table.insert(T._hud, g) end
end
T._hudConn = pg.ChildAdded:Connect(function(g)
	if g:IsA("ScreenGui") and g ~= ui then task.defer(function() g.Enabled = false end) end
end)
pcall(function() StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, false) end)

-- hide real things (player character, real NPCs) every frame: games often reset transparency
function T.hide(inst)
	for _, d in inst:GetDescendants() do
		if d:IsA("BasePart") or d:IsA("Decal") then table.insert(T.hideList, d) end
	end
	for _, d in inst:GetDescendants() do
		if d:IsA("BillboardGui") or d:IsA("SurfaceGui") then d.Enabled = false end
	end
end
if plr.Character then T.hide(plr.Character) end

-- ------------------------------------------------------------------ props: clones that the director places each frame
-- T.mk(source, height) -> object; T.place(o, groundPos, yaw, extraCFrame, scale); T.park(o)
function T.mk(src, height)
	local m = src:Clone()
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then d.Anchored = true; d.CanCollide = false; d.CanQuery = false; d.CanTouch = false
		elseif d:IsA("Script") or d:IsA("LocalScript") then d:Destroy() end
	end
	if not m:IsA("Model") then local mm = Instance.new("Model"); m.Parent = mm; m = mm end
	m.Parent = F
	local o = { m = m, cursc = 1 }
	if height then
		local _, size = m:GetBoundingBox()
		m:ScaleTo(m:GetScale() * height / size.Y)
	end
	local piv = m:GetPivot()
	local bcf, bsize = m:GetBoundingBox()
	o.rot0 = piv.Rotation
	o.off = piv:PointToObjectSpace(bcf.Position - V(0, bsize.Y / 2, 0))  -- bottom-centre in pivot space
	o.h = bsize.Y
	T.park(o)
	return o
end
function T.park(o) o.m:PivotTo(CFrame.new(0, -3000, 0)) end
function T.place(o, pos, yaw, extra, sc)
	sc = sc or 1
	if math.abs(sc - o.cursc) > 1e-3 then
		o.m:ScaleTo(o.m:GetScale() * sc / o.cursc); o.off *= sc / o.cursc; o.h *= sc / o.cursc; o.cursc = sc
	end
	local p = CFrame.new(pos) * CFrame.Angles(0, yaw or 0, 0) * (extra or CFrame.identity) * o.rot0
	p = p + (pos - p:PointToWorldSpace(o.off))
	o.m:PivotTo(p)
end
-- yaw that makes a model's look vector point along dir (fy = extra yaw if the model faces backwards)
function T.yaw(dir, fy) return math.atan2(-dir.X, -dir.Z) + (fy or 0) end

-- particles: clone every ParticleEmitter under `template` onto a point and Emit(n)
function T.emit(template, pos, n)
	local a = Instance.new("Part"); a.Anchored = true; a.Transparency = 1; a.CanCollide = false; a.CanQuery = false
	a.Size = V(1, 1, 1); a.CFrame = CFrame.new(pos); a.Parent = F
	for _, e in template:GetDescendants() do
		if e:IsA("ParticleEmitter") then
			local c = e:Clone(); c.Enabled = false; c.TimeScale = T.mode == "play" and T.speed or 1; c.Parent = a; c:Emit(n or 20)
		end
	end
	game:GetService("Debris"):AddItem(a, 8 / T.speed)
end

-- ------------------------------------------------------------------ actor: clone of the player's avatar, posed by default R15 animations
T.ANIM_IDS = { idle = 507766388, walk = 507777826, run = 913376220, jump = 507765000, fall = 507767968, cheer = 507770677 }
function T.makeActor()
	local ch = plr.Character or plr.CharacterAdded:Wait()
	ch.Archivable = true
	local a = ch:Clone(); a.Name = "Actor"
	for _, d in a:GetDescendants() do
		if d:IsA("Script") or d:IsA("LocalScript") then d:Destroy()
		elseif d:IsA("BasePart") then d.CanCollide = false; d.CanQuery = false end
	end
	local hum = a:FindFirstChildOfClass("Humanoid")
	hum.EvaluateStateMachine = false
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	a.HumanoidRootPart.Anchored = true
	a.Parent = F
	local animator = hum:FindFirstChildOfClass("Animator") or Instance.new("Animator", hum)
	T.ANIM = {}
	for k, id in T.ANIM_IDS do
		local an = Instance.new("Animation"); an.AnimationId = "rbxassetid://" .. id
		T.ANIM[k] = animator:LoadAnimation(an)
	end
	T.A = a
	T.HOFF = hum.HipHeight + a.HumanoidRootPart.Size.Y / 2
	return a
end
-- pose the actor: feet at pos, facing dir, animation `anim` at time `at` (seconds)
function T.actor(pos, dir, anim, at, extra)
	local d = V(dir.X, 0, dir.Z); if d.Magnitude < 1e-3 then d = V(0, 0, -1) end
	local p = pos + V(0, T.HOFF, 0)
	T.A.HumanoidRootPart.CFrame = CFrame.lookAt(p, p + d) * (extra or CFrame.identity)
	for k, tr in T.ANIM do
		if k == anim then
			if not tr.IsPlaying then tr:Play(0, 1, 0) end
			tr:AdjustSpeed(0)
			if tr.Length > 0 then tr.TimePosition = (at or 0) % tr.Length end
		elseif tr.IsPlaying then tr:Stop(0) end
	end
end

-- labels: world-space text drawn later in post (BillboardGuis often don't render in captures)
function T.label(key, text, pos, s, a) table.insert(T.LAB, { key = key, text = text, pos = pos, s = s or 1, a = a or 0 }) end

-- camera helpers
function T.cam(pos, look, fov) cam.CameraType = Enum.CameraType.Scriptable; cam.CFrame = CFrame.lookAt(pos, look); cam.FieldOfView = fov or 70 end
function T.shake(amount, t)
	if amount <= 0 then return end
	cam.CFrame *= CFrame.new(math.noise(t * 23, 1) * amount, math.noise(t * 23, 2) * amount, 0)
		* CFrame.Angles(0, 0, math.noise(t * 17, 3) * amount * 0.02)
end

-- ------------------------------------------------------------------ the loop
T.SHOTS = T.SHOTS or function(t) T.cam(V(0, 50, 0), V(0, 0, -50), 70) end
function T.update(t)
	table.clear(T.LAB)
	if T.clock then Lighting.ClockTime = T.clock end
	T.SHOTS(t)
end
local frameN = 0
RS:BindToRenderStep("TrailerDir", Enum.RenderPriority.Last.Value + 10, function()
	if T.mode == "dump" then return end
	frameN += 1
	if frameN % 10 == 0 then for _, d in T.hideList do d.LocalTransparencyModifier = 1 end end
	cam.CameraType = Enum.CameraType.Scriptable
	local t
	if T.mode == "play" then
		t = math.min(T.tStart + (os.clock() - T.t0) * T.speed, T.TOTAL)
		for _, ev in T.EV do if T.lastT < ev[1] and t >= ev[1] then task.spawn(ev[2]) end end
		T.lastT = t
	elseif T.mode == "wait" then t = T.tStart else t = T.pt end
	local ok, err = pcall(T.update, t)
	if not ok and not T.err then T.err = tostring(err) end
end)

function T.preview(t) T.mode = "preview"; T.pt = t; sync.Visible = false end  -- seg() leaves the sync frame up
function T.arm(start) T.tStart = start or 0; T.mode = "wait"; sync.Visible = true end
function T.go(start)
	for _, e in F:GetDescendants() do if e:IsA("ParticleEmitter") then e.TimeScale = T.speed end end
	T.tStart = start; T.t0 = os.clock(); T.lastT = start - 1e-3; sync.Visible = false; T.mode = "play"
end
-- play [s, e) in slow motion, then show the sync frame again holding `nextStart`
function T.seg(s, e, nextStart)
	T.go(s)
	while T.tStart + (os.clock() - T.t0) * T.speed < e do task.wait(0.03) end
	T.arm(nextStart or e)
	return string.format("seg %.2f-%.2f err=%s", s, e, tostring(T.err))
end
-- run the shot function at 30 fps steps and project labels: "frame=key|text|x|y|scale|alpha;..."
function T.dumpLabels(f0, f1, step)
	T.mode = "dump"
	local vs = cam.ViewportSize
	local out = { string.format("VS=%dx%d", vs.X, vs.Y) }
	for fr = f0, f1, step or 2 do
		T.update(fr / 30)
		local parts = {}
		for _, l in T.LAB do
			local sp = cam:WorldToViewportPoint(l.pos)
			if sp.Z > 0 then
				table.insert(parts, string.format("%s|%s|%.3f|%.3f|%.2f|%.2f", l.key, l.text, sp.X / vs.X, sp.Y / vs.Y, l.s, l.a))
			end
		end
		if #parts > 0 then table.insert(out, fr .. "=" .. table.concat(parts, ";")) end
	end
	T.mode = "preview"
	return table.concat(out, "\n")
end
function T.cleanup()
	pcall(function() RS:UnbindFromRenderStep("TrailerDir") end)
	if T._hudConn then T._hudConn:Disconnect() end
	for _, g in T._hud do g.Enabled = true end
	for _, d in T.hideList do d.LocalTransparencyModifier = 0 end
	pcall(function() StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, true) end)
	F:Destroy(); ui:Destroy()
	cam.CameraType = Enum.CameraType.Custom; cam.FieldOfView = 70
	_G.TR = nil
end
return "director ready"
