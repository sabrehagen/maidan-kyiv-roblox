-- MaidanHUD.client.lua
-- Minimalist explorer HUD for Maidan Nezalezhnosti (Kyiv, Winter 2013-2014):
--   - Landmark teleport bookmarks (Plaza, Independence Spire, Hotel Ukraine, Conservatory, Trade Unions, Bus Station)
--   - Aerial Drone Camera toggle (smooth orbit view over the entire square)
--   - Lighting preset switcher (Blue Hour, Golden Dusk, Winter Night, Crisp Morning)
--   - Citizen dialogue subtitle card when pressing E near citizens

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

-- Build ScreenGui
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "MaidanExplorerHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = playerGui

-- Top-left title banner
local header = Instance.new("Frame")
header.Name = "Header"
header.Size = UDim2.new(0, 340, 0, 62)
header.Position = UDim2.new(0, 16, 0, 16)
header.BackgroundColor3 = Color3.fromRGB(14, 20, 34)
header.BackgroundTransparency = 0.22
header.BorderSizePixel = 0
header.Parent = screenGui

local headerCorner = Instance.new("UICorner")
headerCorner.CornerRadius = UDim.new(0, 10)
headerCorner.Parent = header

-- Ukrainian flag accent bar on left edge
local flagTop = Instance.new("Frame")
flagTop.Size = UDim2.new(0, 6, 0.5, 0)
flagTop.Position = UDim2.new(0, 0, 0, 0)
flagTop.BackgroundColor3 = Color3.fromRGB(0, 87, 183)
flagTop.BorderSizePixel = 0
flagTop.Parent = header

local flagBottom = Instance.new("Frame")
flagBottom.Size = UDim2.new(0, 6, 0.5, 0)
flagBottom.Position = UDim2.new(0, 0, 0.5, 0)
flagBottom.BackgroundColor3 = Color3.fromRGB(255, 221, 0)
flagBottom.BorderSizePixel = 0
flagBottom.Parent = header

local titleLbl = Instance.new("TextLabel")
titleLbl.Size = UDim2.new(1, -20, 0, 28)
titleLbl.Position = UDim2.new(0, 16, 0, 6)
titleLbl.BackgroundTransparency = 1
titleLbl.Text = "МАЙДАН НЕЗАЛЕЖНОСТІ  •  KYIV"
titleLbl.TextColor3 = Color3.fromRGB(245, 248, 255)
titleLbl.TextXAlignment = Enum.TextXAlignment.Left
titleLbl.Font = Enum.Font.GothamBold
titleLbl.TextSize = 15
titleLbl.Parent = header

local subLbl = Instance.new("TextLabel")
subLbl.Size = UDim2.new(1, -20, 0, 20)
subLbl.Position = UDim2.new(0, 16, 0, 34)
subLbl.BackgroundTransparency = 1
subLbl.Text = "Independence Square • Winter 2013–2014  |  Press E near citizens"
subLbl.TextColor3 = Color3.fromRGB(178, 194, 222)
subLbl.TextXAlignment = Enum.TextXAlignment.Left
subLbl.Font = Enum.Font.Gotham
subLbl.TextSize = 11
subLbl.Parent = header

-- Right-side control panel
local panel = Instance.new("Frame")
panel.Name = "ControlsPanel"
panel.Size = UDim2.new(0, 196, 0, 372)
panel.Position = UDim2.new(1, -212, 0, 16)
panel.BackgroundColor3 = Color3.fromRGB(14, 20, 34)
panel.BackgroundTransparency = 0.24
panel.BorderSizePixel = 0
panel.Parent = screenGui

local panelCorner = Instance.new("UICorner")
panelCorner.CornerRadius = UDim.new(0, 10)
panelCorner.Parent = panel

local panelLayout = Instance.new("UIListLayout")
panelLayout.Padding = UDim.new(0, 5)
panelLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
panelLayout.Parent = panel

local panelPad = Instance.new("UIPadding")
panelPad.PaddingTop = UDim.new(0, 10)
panelPad.PaddingBottom = UDim.new(0, 10)
panelPad.PaddingLeft = UDim.new(0, 10)
panelPad.PaddingRight = UDim.new(0, 10)
panelPad.Parent = panel

local function addSectionHeader(text)
	local lbl = Instance.new("TextLabel")
	lbl.Size = UDim2.new(1, 0, 0, 18)
	lbl.BackgroundTransparency = 1
	lbl.Text = text
	lbl.TextColor3 = Color3.fromRGB(255, 218, 72)
	lbl.TextXAlignment = Enum.TextXAlignment.Left
	lbl.Font = Enum.Font.GothamBold
	lbl.TextSize = 11
	lbl.Parent = panel
end

local function addButton(text, accentColor, onClick)
	local btn = Instance.new("TextButton")
	btn.Size = UDim2.new(1, 0, 0, 26)
	btn.BackgroundColor3 = accentColor or Color3.fromRGB(30, 42, 68)
	btn.BackgroundTransparency = 0.15
	btn.BorderSizePixel = 0
	btn.Text = text
	btn.TextColor3 = Color3.fromRGB(240, 245, 255)
	btn.Font = Enum.Font.GothamSemibold
	btn.TextSize = 12
	btn.AutoButtonColor = true
	btn.Parent = panel

	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, 6)
	c.Parent = btn

	btn.MouseButton1Click:Connect(onClick)
	return btn
end

-- Drone orbit camera state
local droneActive = false
local droneAngle = 0.5
local droneBtn

local function setDroneMode(enabled)
	droneActive = enabled
	local cam = workspace.CurrentCamera
	if not cam then return end
	if enabled then
		cam.CameraType = Enum.CameraType.Scriptable
		if droneBtn then
			droneBtn.Text = "Exit Aerial Drone"
			droneBtn.BackgroundColor3 = Color3.fromRGB(0, 102, 204)
		end
	else
		cam.CameraType = Enum.CameraType.Custom
		if droneBtn then
			droneBtn.Text = "Aerial Drone Orbit"
			droneBtn.BackgroundColor3 = Color3.fromRGB(40, 62, 98)
		end
	end
end

addSectionHeader("LANDMARKS")
local landmarks = {
	{ label = "Main Plaza & Stage", key = "Plaza" },
	{ label = "Independence Spire", key = "Spire" },
	{ label = "Hotel Ukraine Terrace", key = "Hotel" },
	{ label = "Kyiv Conservatory", key = "Conservatory" },
	{ label = "Trade Unions & Clock", key = "TradeUnions" },
	{ label = "Bus Station & Metro", key = "BusStation" },
}

for _, lm in ipairs(landmarks) do
	addButton(lm.label, Color3.fromRGB(28, 38, 60), function()
		setDroneMode(false)
		TeleportEvent:FireServer(lm.key)
	end)
end

droneBtn = addButton("Aerial Drone Orbit", Color3.fromRGB(40, 62, 98), function()
	setDroneMode(not droneActive)
end)

addSectionHeader("ATMOSPHERE")
local moods = {
	{ label = "Blue Hour Snow", key = "BlueHour" },
	{ label = "Golden Winter Dusk", key = "GoldenDusk" },
	{ label = "Kyiv Night Lights", key = "WinterNight" },
	{ label = "Crisp Winter Morning", key = "CrispMorning" },
}
for _, m in ipairs(moods) do
	addButton(m.label, Color3.fromRGB(36, 44, 64), function()
		SetLightingEvent:FireServer(m.key)
	end)
end

-- Citizen dialogue card at bottom center
local dialogueFrame = Instance.new("Frame")
dialogueFrame.Name = "DialogueCard"
dialogueFrame.Size = UDim2.new(0, 560, 0, 104)
dialogueFrame.Position = UDim2.new(0.5, -280, 1, -128)
dialogueFrame.BackgroundColor3 = Color3.fromRGB(12, 18, 32)
dialogueFrame.BackgroundTransparency = 0.14
dialogueFrame.BorderSizePixel = 0
dialogueFrame.Visible = false
dialogueFrame.Parent = screenGui

local dCorner = Instance.new("UICorner")
dCorner.CornerRadius = UDim.new(0, 12)
dCorner.Parent = dialogueFrame

local dSpeaker = Instance.new("TextLabel")
dSpeaker.Size = UDim2.new(1, -28, 0, 24)
dSpeaker.Position = UDim2.new(0, 14, 0, 10)
dSpeaker.BackgroundTransparency = 1
dSpeaker.Text = ""
dSpeaker.TextColor3 = Color3.fromRGB(255, 221, 0)
dSpeaker.TextXAlignment = Enum.TextXAlignment.Left
dSpeaker.Font = Enum.Font.GothamBold
dSpeaker.TextSize = 14
dSpeaker.Parent = dialogueFrame

local dBody = Instance.new("TextLabel")
dBody.Size = UDim2.new(1, -28, 0, 60)
dBody.Position = UDim2.new(0, 14, 0, 36)
dBody.BackgroundTransparency = 1
dBody.Text = ""
dBody.TextColor3 = Color3.fromRGB(236, 242, 255)
dBody.TextXAlignment = Enum.TextXAlignment.Left
dBody.TextYAlignment = Enum.TextYAlignment.Top
dBody.TextWrapped = true
dBody.Font = Enum.Font.Gotham
dBody.TextSize = 13
dBody.Parent = dialogueFrame

local hideToken = 0
CitizenDialogueEvent.OnClientEvent:Connect(function(speaker, line)
	hideToken += 1
	local myToken = hideToken
	dSpeaker.Text = speaker
	dBody.Text = line
	dialogueFrame.Visible = true
	dialogueFrame.BackgroundTransparency = 0.14
	task.delay(8.5, function()
		if hideToken == myToken then
			local tw = TweenService:Create(dialogueFrame, TweenInfo.new(0.5), { BackgroundTransparency = 1 })
			tw:Play()
			task.wait(0.5)
			if hideToken == myToken then
				dialogueFrame.Visible = false
			end
		end
	end)
end)

-- Drone camera orbit loop
RunService.RenderStepped:Connect(function(dt)
	if not droneActive then return end
	local cam = workspace.CurrentCamera
	if not cam then return end
	droneAngle += dt * 0.14
	local center = Vector3.new(0, 48, 8)
	local radius = 215
	local camPos = Vector3.new(
		center.X + math.cos(droneAngle) * radius,
		118 + math.sin(droneAngle * 0.5) * 18,
		center.Z + math.sin(droneAngle) * radius
	)
	cam.CFrame = CFrame.lookAt(camPos, Vector3.new(0, 32, -12))
end)
