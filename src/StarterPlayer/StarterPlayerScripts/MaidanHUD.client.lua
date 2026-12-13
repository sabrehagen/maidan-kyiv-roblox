-- MaidanHUD.client.lua
-- Minimalist Explorer HUD for Maidan Nezalezhnosti (Kyiv, Winter 2013-2014)
-- Includes the exact Historic Photo Overlook camera angle + Aerial Drone Orbit + Landmark Teleports + Lighting Moods

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local remotes = ReplicatedStorage:WaitForChild("MaidanRemotes")

local SetLightingEvent = remotes:WaitForChild("SetLightingPreset")
local CitizenDialogueEvent = remotes:WaitForChild("CitizenDialogue")
local TeleportEvent = remotes:WaitForChild("TeleportLandmark")

local screenGui = Instance.new("ScreenGui")
screenGui.Name = "MaidanExplorerHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = playerGui

-- Top-left title banner
local header = Instance.new("Frame")
header.Size = UDim2.new(0, 355, 0, 62)
header.Position = UDim2.new(0, 16, 0, 16)
header.BackgroundColor3 = Color3.fromRGB(16, 20, 28)
header.BackgroundTransparency = 0.22
header.BorderSizePixel = 0
header.Parent = screenGui

local hc = Instance.new("UICorner")
hc.CornerRadius = UDim.new(0, 10)
hc.Parent = header

local flagTop = Instance.new("Frame")
flagTop.Size = UDim2.new(0, 6, 0.5, 0)
flagTop.BackgroundColor3 = Color3.fromRGB(0, 87, 183)
flagTop.BorderSizePixel = 0
flagTop.Parent = header

local flagBot = Instance.new("Frame")
flagBot.Size = UDim2.new(0, 6, 0.5, 0)
flagBot.Position = UDim2.new(0, 0, 0.5, 0)
flagBot.BackgroundColor3 = Color3.fromRGB(255, 221, 0)
flagBot.BorderSizePixel = 0
flagBot.Parent = header

local titleLbl = Instance.new("TextLabel")
titleLbl.Size = UDim2.new(1, -20, 0, 28)
titleLbl.Position = UDim2.new(0, 16, 0, 6)
titleLbl.BackgroundTransparency = 1
titleLbl.Text = "МАЙДАН НЕЗАЛЕЖНОСТІ  •  KYIV"
titleLbl.TextColor3 = Color3.fromRGB(242, 245, 250)
titleLbl.TextXAlignment = Enum.TextXAlignment.Left
titleLbl.Font = Enum.Font.GothamBold
titleLbl.TextSize = 15
titleLbl.Parent = header

local subLbl = Instance.new("TextLabel")
subLbl.Size = UDim2.new(1, -20, 0, 20)
subLbl.Position = UDim2.new(0, 16, 0, 34)
subLbl.BackgroundTransparency = 1
subLbl.Text = "Independence Square • Winter 2013–2014  |  E to talk"
subLbl.TextColor3 = Color3.fromRGB(182, 192, 208)
subLbl.TextXAlignment = Enum.TextXAlignment.Left
subLbl.Font = Enum.Font.Gotham
subLbl.TextSize = 11
subLbl.Parent = header

-- Right-side control panel
local panel = Instance.new("Frame")
panel.Size = UDim2.new(0, 210, 0, 562)
panel.Position = UDim2.new(1, -226, 0, 16)
panel.BackgroundColor3 = Color3.fromRGB(16, 20, 28)
panel.BackgroundTransparency = 0.24
panel.BorderSizePixel = 0
panel.Parent = screenGui

local pc = Instance.new("UICorner")
pc.CornerRadius = UDim.new(0, 10)
pc.Parent = panel

local layout = Instance.new("UIListLayout")
layout.Padding = UDim.new(0, 5)
layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
layout.Parent = panel

local pad = Instance.new("UIPadding")
pad.PaddingTop = UDim.new(0, 10)
pad.PaddingBottom = UDim.new(0, 10)
pad.PaddingLeft = UDim.new(0, 10)
pad.PaddingRight = UDim.new(0, 10)
pad.Parent = panel

local function addHeader(text)
	local lbl = Instance.new("TextLabel")
	lbl.Size = UDim2.new(1, 0, 0, 16)
	lbl.BackgroundTransparency = 1
	lbl.Text = text
	lbl.TextColor3 = Color3.fromRGB(245, 212, 68)
	lbl.TextXAlignment = Enum.TextXAlignment.Left
	lbl.Font = Enum.Font.GothamBold
	lbl.TextSize = 11
	lbl.Parent = panel
end

local function addBtn(text, bg, cb)
	local btn = Instance.new("TextButton")
	btn.Size = UDim2.new(1, 0, 0, 25)
	btn.BackgroundColor3 = bg or Color3.fromRGB(34, 42, 58)
	btn.BackgroundTransparency = 0.14
	btn.BorderSizePixel = 0
	btn.Text = text
	btn.TextColor3 = Color3.fromRGB(238, 242, 248)
	btn.Font = Enum.Font.GothamSemibold
	btn.TextSize = 12
	btn.Parent = panel

	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, 6)
	c.Parent = btn

	btn.MouseButton1Click:Connect(cb)
	return btn
end

-- Camera modes: "Walk", "PhotoAngle", "Satellite", "Drone"
local camMode = "Walk"
local droneAngle = 0.2
local photoBtn, satBtn, droneBtn

local function setCamMode(mode)
	camMode = mode
	local cam = workspace.CurrentCamera
	if not cam then return end
	if mode == "Walk" then
		cam.CameraType = Enum.CameraType.Custom
	elseif mode == "PhotoAngle" then
		cam.CameraType = Enum.CameraType.Scriptable
		cam.FieldOfView = 72
		cam.CFrame = CFrame.lookAt(Vector3.new(96, 82, -44), Vector3.new(-42, 26, 152))
	elseif mode == "Satellite" then
		cam.CameraType = Enum.CameraType.Scriptable
		cam.FieldOfView = 55
		cam.CFrame = CFrame.lookAt(Vector3.new(20, 560, 22), Vector3.new(20, 0, 20))
	elseif mode == "Drone" then
		cam.CameraType = Enum.CameraType.Scriptable
		cam.FieldOfView = 68
	end
	if photoBtn then
		photoBtn.BackgroundColor3 = (mode == "PhotoAngle") and Color3.fromRGB(0, 96, 192) or Color3.fromRGB(40, 56, 82)
	end
	if satBtn then
		satBtn.BackgroundColor3 = (mode == "Satellite") and Color3.fromRGB(0, 96, 192) or Color3.fromRGB(40, 56, 82)
	end
	if droneBtn then
		droneBtn.BackgroundColor3 = (mode == "Drone") and Color3.fromRGB(0, 96, 192) or Color3.fromRGB(40, 56, 82)
	end
end

addHeader("CAMERA VIEWS")
photoBtn = addBtn("Trade Unions Photo Angle", Color3.fromRGB(40, 56, 82), function()
	setCamMode(camMode == "PhotoAngle" and "Walk" or "PhotoAngle")
end)
satBtn = addBtn("Satellite Overhead Map", Color3.fromRGB(40, 56, 82), function()
	setCamMode(camMode == "Satellite" and "Walk" or "Satellite")
end)
droneBtn = addBtn("Aerial Drone Orbit", Color3.fromRGB(40, 56, 82), function()
	setCamMode(camMode == "Drone" and "Walk" or "Drone")
end)

addHeader("WALK LANDMARKS")
for _, lm in ipairs({
	{ "Khreshchatyk & Stage", "Plaza" },
	{ "Independence Spire", "Spire" },
	{ "Hotel Ukraine Hill", "Hotel" },
	{ "Kyiv Conservatory", "Conservatory" },
	{ "Trade Unions & Clock", "TradeUnions" },
	{ "Main Post Office", "PostOffice" },
	{ "North Plaza & Dome", "NorthDome" },
	{ "Bus Station & Metro", "BusStation" },
	{ "Underground Metro", "Underground" },
	{ "Globus Mall Atrium", "GlobusAtrium" },
}) do
	addBtn(lm[1], Color3.fromRGB(30, 38, 52), function()
		setCamMode("Walk")
		TeleportEvent:FireServer(lm[2])
	end)
end

addHeader("ATMOSPHERE")
for _, m in ipairs({
	{ "Overcast Photo (Default)", "OvercastPhoto" },
	{ "Blue Hour Snow", "BlueHour" },
	{ "Golden Winter Dusk", "GoldenDusk" },
	{ "Kyiv Night Lights", "WinterNight" },
}) do
	addBtn(m[1], Color3.fromRGB(38, 44, 58), function()
		SetLightingEvent:FireServer(m[2])
	end)
end

-- Dialogue card
local dFrame = Instance.new("Frame")
dFrame.Size = UDim2.new(0, 560, 0, 100)
dFrame.Position = UDim2.new(0.5, -280, 1, -124)
dFrame.BackgroundColor3 = Color3.fromRGB(14, 18, 28)
dFrame.BackgroundTransparency = 0.14
dFrame.BorderSizePixel = 0
dFrame.Visible = false
dFrame.Parent = screenGui

local dc = Instance.new("UICorner")
dc.CornerRadius = UDim.new(0, 12)
dc.Parent = dFrame

local dSpeaker = Instance.new("TextLabel")
dSpeaker.Size = UDim2.new(1, -28, 0, 24)
dSpeaker.Position = UDim2.new(0, 14, 0, 10)
dSpeaker.BackgroundTransparency = 1
dSpeaker.Text = ""
dSpeaker.TextColor3 = Color3.fromRGB(248, 214, 62)
dSpeaker.TextXAlignment = Enum.TextXAlignment.Left
dSpeaker.Font = Enum.Font.GothamBold
dSpeaker.TextSize = 14
dSpeaker.Parent = dFrame

local dBody = Instance.new("TextLabel")
dBody.Size = UDim2.new(1, -28, 0, 56)
dBody.Position = UDim2.new(0, 14, 0, 36)
dBody.BackgroundTransparency = 1
dBody.Text = ""
dBody.TextColor3 = Color3.fromRGB(236, 240, 248)
dBody.TextXAlignment = Enum.TextXAlignment.Left
dBody.TextYAlignment = Enum.TextYAlignment.Top
dBody.TextWrapped = true
dBody.Font = Enum.Font.Gotham
dBody.TextSize = 13
dBody.Parent = dFrame

local hideTok = 0
CitizenDialogueEvent.OnClientEvent:Connect(function(speaker, line)
	hideTok += 1
	local tok = hideTok
	dSpeaker.Text = speaker
	dBody.Text = line
	dFrame.Visible = true
	dFrame.BackgroundTransparency = 0.14
	task.delay(8.5, function()
		if hideTok == tok then
			TweenService:Create(dFrame, TweenInfo.new(0.5), { BackgroundTransparency = 1 }):Play()
			task.wait(0.5)
			if hideTok == tok then dFrame.Visible = false end
		end
	end)
end)

RunService.RenderStepped:Connect(function(dt)
	if camMode ~= "Drone" then return end
	local cam = workspace.CurrentCamera
	if not cam then return end
	droneAngle += dt * 0.11
	local r = 270
	cam.CFrame = CFrame.lookAt(
		Vector3.new(math.cos(droneAngle) * r + 10, 145 + math.sin(droneAngle * 0.6) * 20, math.sin(droneAngle) * r + 40),
		Vector3.new(10, 26, 60)
	)
end)
