-- MaidanRuntime.server.lua
-- Brings Maidan Nezalezhnosti (Kyiv, Winter 2013-2014) to life on Play:
--   - Applies glowing Ukrainian signage (Hotel Ukraine, Trade Unions Clock, Bus Station, Civic Stage, Placards)
--   - Spawns gentle winter snow particles and subtle warm air shimmer
--   - Animates waving Ukrainian flags, subtle crowd sway/look-around, and Trade Unions live clock
--   - Attaches interactive ProximityPrompts to citizens (standalone civic quotes + optional erika:8100 local LLM)
--   - Handles lighting preset switches requested from the client HUD

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")

------------------------------------------------------------------------
-- OPTIONAL LOCAL LLM CONFIG (erika:8100)
-- Enable "Allow HTTP Requests" in Studio Game Settings -> Security,
-- set USE_LOCAL_LLM = true, and set ERIKA_URL to your erika LAN/Tailscale IP.
------------------------------------------------------------------------
local USE_LOCAL_LLM = false
local ERIKA_URL = "http://192.168.1.12:8100/v1/chat/completions"
local ERIKA_MODEL = "qwen3.6-35b-a3b-awq"
local ERIKA_API_KEY = "" -- Optional Bearer token if gateway requires auth remotely

-- Ensure RemoteEvents exist
local remotes = ReplicatedStorage:FindFirstChild("MaidanRemotes")
if not remotes then
	remotes = Instance.new("Folder")
	remotes.Name = "MaidanRemotes"
	remotes.Parent = ReplicatedStorage
end

local function ensureRemote(name)
	local r = remotes:FindFirstChild(name)
	if not r then
		r = Instance.new("RemoteEvent")
		r.Name = name
		r.Parent = remotes
	end
	return r
end

local SetLightingEvent = ensureRemote("SetLightingPreset")
local CitizenDialogueEvent = ensureRemote("CitizenDialogue")
local TeleportEvent = ensureRemote("TeleportLandmark")

------------------------------------------------------------------------
-- LIGHTING PRESETS (Future Lighting showcase)
------------------------------------------------------------------------
local PRESETS = {
	BlueHour = {
		ClockTime = 17.35,
		Brightness = 1.65,
		Ambient = Color3.fromRGB(48, 58, 82),
		OutdoorAmbient = Color3.fromRGB(58, 72, 102),
		ColorShift_Top = Color3.fromRGB(95, 130, 195),
		ColorShift_Bottom = Color3.fromRGB(55, 50, 62),
		ExposureCompensation = 0.2,
		FogColor = Color3.fromRGB(36, 48, 72),
		AtmDensity = 0.34,
		AtmOffset = 0.15,
		AtmColor = Color3.fromRGB(130, 158, 205),
		AtmDecay = Color3.fromRGB(48, 62, 95),
		AtmHaze = 2.2,
		BloomIntensity = 0.45,
		BloomThreshold = 1.35,
	},
	GoldenDusk = {
		ClockTime = 16.45,
		Brightness = 2.25,
		Ambient = Color3.fromRGB(82, 70, 68),
		OutdoorAmbient = Color3.fromRGB(110, 92, 84),
		ColorShift_Top = Color3.fromRGB(255, 178, 118),
		ColorShift_Bottom = Color3.fromRGB(92, 74, 88),
		ExposureCompensation = 0.1,
		FogColor = Color3.fromRGB(135, 112, 118),
		AtmDensity = 0.30,
		AtmOffset = 0.22,
		AtmColor = Color3.fromRGB(232, 178, 146),
		AtmDecay = Color3.fromRGB(122, 86, 98),
		AtmHaze = 1.8,
		BloomIntensity = 0.38,
		BloomThreshold = 1.45,
	},
	WinterNight = {
		ClockTime = 21.0,
		Brightness = 0.9,
		Ambient = Color3.fromRGB(28, 36, 56),
		OutdoorAmbient = Color3.fromRGB(32, 42, 66),
		ColorShift_Top = Color3.fromRGB(42, 62, 105),
		ColorShift_Bottom = Color3.fromRGB(28, 28, 38),
		ExposureCompensation = 0.35,
		FogColor = Color3.fromRGB(18, 26, 42),
		AtmDensity = 0.38,
		AtmOffset = 0.10,
		AtmColor = Color3.fromRGB(70, 92, 138),
		AtmDecay = Color3.fromRGB(22, 32, 54),
		AtmHaze = 2.6,
		BloomIntensity = 0.58,
		BloomThreshold = 1.2,
	},
	CrispMorning = {
		ClockTime = 9.2,
		Brightness = 2.8,
		Ambient = Color3.fromRGB(112, 122, 138),
		OutdoorAmbient = Color3.fromRGB(145, 158, 178),
		ColorShift_Top = Color3.fromRGB(215, 232, 255),
		ColorShift_Bottom = Color3.fromRGB(145, 152, 165),
		ExposureCompensation = -0.05,
		FogColor = Color3.fromRGB(190, 208, 230),
		AtmDensity = 0.24,
		AtmOffset = 0.28,
		AtmColor = Color3.fromRGB(205, 224, 245),
		AtmDecay = Color3.fromRGB(145, 172, 208),
		AtmHaze = 1.2,
		BloomIntensity = 0.22,
		BloomThreshold = 1.8,
	},
}

local function applyLightingPreset(presetName)
	local p = PRESETS[presetName] or PRESETS.BlueHour
	Lighting.ClockTime = p.ClockTime
	Lighting.Brightness = p.Brightness
	Lighting.Ambient = p.Ambient
	Lighting.OutdoorAmbient = p.OutdoorAmbient
	Lighting.ColorShift_Top = p.ColorShift_Top
	Lighting.ColorShift_Bottom = p.ColorShift_Bottom
	Lighting.ExposureCompensation = p.ExposureCompensation
	Lighting.GlobalShadows = true
	Lighting.EnvironmentDiffuseScale = 0.7
	Lighting.EnvironmentSpecularScale = 0.85

	local atm = Lighting:FindFirstChildOfClass("Atmosphere")
	if atm then
		atm.Density = p.AtmDensity
		atm.Offset = p.AtmOffset
		atm.Color = p.AtmColor
		atm.Decay = p.AtmDecay
		atm.Haze = p.AtmHaze
	end
	local bloom = Lighting:FindFirstChildOfClass("BloomEffect")
	if bloom then
		bloom.Intensity = p.BloomIntensity
		bloom.Threshold = p.BloomThreshold
	end
end

applyLightingPreset("BlueHour")

SetLightingEvent.OnServerEvent:Connect(function(_player, presetName)
	if type(presetName) == "string" and PRESETS[presetName] then
		applyLightingPreset(presetName)
	end
end)

------------------------------------------------------------------------
-- TELEPORT LANDMARKS
------------------------------------------------------------------------
local LANDMARK_SPAWNS = {
	Plaza = CFrame.new(0, 5, 58) * CFrame.Angles(0, 0, 0),
	Spire = CFrame.new(0, 5, 10) * CFrame.Angles(0, 0, 0),
	Hotel = CFrame.new(0, 42, -96) * CFrame.Angles(0, math.pi, 0),
	Conservatory = CFrame.new(-74, 5, 10) * CFrame.Angles(0, -math.pi / 2, 0),
	TradeUnions = CFrame.new(26, 5, 118) * CFrame.Angles(0, math.pi, 0),
	BusStation = CFrame.new(112, 5, 106) * CFrame.Angles(0, math.pi, 0),
}

TeleportEvent.OnServerEvent:Connect(function(player, key)
	local target = LANDMARK_SPAWNS[key]
	if not target then return end
	local char = player.Character
	if char and char.PrimaryPart then
		char:PivotTo(target)
	elseif char then
		local hrp = char:FindFirstChild("HumanoidRootPart")
		if hrp then
			hrp.CFrame = target
		end
	end
end)

------------------------------------------------------------------------
-- SURFACE GUI SIGNAGE HELPER
------------------------------------------------------------------------
local function attachSign(part, face, text, bgColor, textColor, bgTransparency, font, boldStroke)
	if not part or not part:IsA("BasePart") then return nil end
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 36
	gui.LightInfluence = 0.15
	gui.Brightness = 1.6
	gui.AlwaysOnTop = false
	gui.Parent = part

	local frame = Instance.new("Frame")
	frame.Size = UDim2.new(1, 0, 1, 0)
	frame.BackgroundColor3 = bgColor
	frame.BackgroundTransparency = bgTransparency or 0
	frame.BorderSizePixel = 0
	frame.Parent = gui

	local label = Instance.new("TextLabel")
	label.Size = UDim2.new(0.94, 0, 0.88, 0)
	label.Position = UDim2.new(0.03, 0, 0.06, 0)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextColor3 = textColor
	label.TextScaled = true
	label.Font = font or Enum.Font.GothamBold
	if boldStroke then
		label.TextStrokeTransparency = 0.25
		label.TextStrokeColor3 = Color3.fromRGB(10, 16, 28)
	end
	label.Parent = frame
	return label
end

-- Locate tagged signage parts created in the XML place
local clockLabels = {}

local function setupWorldSignage()
	for _, desc in ipairs(workspace:GetDescendants()) do
		if desc:IsA("BasePart") then
			local n = desc.Name
			if n == "HotelUkraineSignBoard" then
				attachSign(desc, Enum.NormalId.Back, "ГОТЕЛЬ  «УКРАЇНА»  •  HOTEL UKRAINE", Color3.fromRGB(28, 34, 48), Color3.fromRGB(255, 224, 128), 0.1, Enum.Font.Antique, true)
			elseif n == "StageBannerMain" then
				attachSign(desc, Enum.NormalId.Back, "МАЙДАН НЕЗАЛЕЖНОСТІ  •  КИЇВ\nУКРАЇНА — ЦЕ ЄВРОПА", Color3.fromRGB(0, 87, 183), Color3.fromRGB(255, 221, 0), 0.0, Enum.Font.GothamBlack, true)
			elseif n == "ConservatorySign" then
				attachSign(desc, Enum.NormalId.Right, "НАЦІОНАЛЬНА МУЗИЧНА АКАДЕМІЯ УКРАЇНИ", Color3.fromRGB(52, 42, 34), Color3.fromRGB(250, 236, 198), 0.05, Enum.Font.Antique, false)
			elseif n == "PostOfficeSign" then
				attachSign(desc, Enum.NormalId.Front, "ГОЛОВПОШТАМТ  •  УКРПОШТА", Color3.fromRGB(36, 46, 72), Color3.fromRGB(255, 218, 92), 0.05, Enum.Font.GothamBold, false)
			elseif n == "TradeUnionsClockFace" then
				for _, face in ipairs({Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right}) do
					local lbl = attachSign(desc, face, "19:45\n-4°C  КИЇВ", Color3.fromRGB(10, 14, 24), Color3.fromRGB(255, 212, 72), 0.0, Enum.Font.Code, false)
					if lbl then
						table.insert(clockLabels, lbl)
					end
				end
			elseif n == "BusStationSign" then
				attachSign(desc, Enum.NormalId.Front, "АВТОБУСНА ЗУПИНКА  •  МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(0, 87, 183), Color3.fromRGB(255, 255, 255), 0.0, Enum.Font.GothamBold, false)
				attachSign(desc, Enum.NormalId.Back, "АВТОБУСНА ЗУПИНКА  •  МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(0, 87, 183), Color3.fromRGB(255, 255, 255), 0.0, Enum.Font.GothamBold, false)
			elseif n == "BusTimetableBoard" then
				attachSign(desc, Enum.NormalId.Front, "КИЇВПАСТРАНС\n№ 24  Музей — Майдан — Залізничний вокзал\n№ 62  Ботанічний сад — Контрактова пл.\n№ 114 Вокзал — Троєщина", Color3.fromRGB(238, 242, 248), Color3.fromRGB(18, 32, 62), 0.0, Enum.Font.GothamSemibold, false)
			elseif n == "BusDestFront" then
				attachSign(desc, Enum.NormalId.Left, "24  МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(16, 18, 22), Color3.fromRGB(255, 196, 38), 0.0, Enum.Font.Code, false)
			elseif n == "BusDestSide" then
				attachSign(desc, Enum.NormalId.Front, "24  КИЇВ  •  ХРЕЩАТИК — ВОКЗАЛ", Color3.fromRGB(16, 18, 22), Color3.fromRGB(255, 196, 38), 0.0, Enum.Font.Code, false)
			elseif n == "MetroSignBoard" then
				attachSign(desc, Enum.NormalId.Front, "М   МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(18, 92, 54), Color3.fromRGB(255, 255, 255), 0.0, Enum.Font.GothamBlack, false)
				attachSign(desc, Enum.NormalId.Back, "М   МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(18, 92, 54), Color3.fromRGB(255, 255, 255), 0.0, Enum.Font.GothamBlack, false)
			elseif n == "TeaTentSign" then
				attachSign(desc, Enum.NormalId.Front, "ГАРЯЧИЙ ЧАЙ  •  HOT TEA & WARMING TENT", Color3.fromRGB(255, 221, 0), Color3.fromRGB(0, 62, 138), 0.0, Enum.Font.GothamBold, false)
				attachSign(desc, Enum.NormalId.Back, "ГАРЯЧИЙ ЧАЙ  •  HOT TEA & WARMING TENT", Color3.fromRGB(255, 221, 0), Color3.fromRGB(0, 62, 138), 0.0, Enum.Font.GothamBold, false)
			elseif n == "CoffeeKioskSign" then
				attachSign(desc, Enum.NormalId.Front, "КАВА  •  ЧАЙ  •  КИЇВСЬКА ВИПІЧКА", Color3.fromRGB(48, 30, 22), Color3.fromRGB(255, 226, 152), 0.0, Enum.Font.GothamBold, false)
			elseif string.sub(n, 1, 8) == "Placard_" then
				local idx = tonumber(string.sub(n, 9)) or 1
				local slogans = {
					"УКРАЇНА\nЦЕ ЄВРОПА",
					"СЛАВА\nУКРАЇНІ!",
					"КИЇВ\nРАЗОМ",
					"МАЙДАН\nНЕЗАЛЕЖНОСТІ",
					"СВОБОДА\nІ ГІДНІСТЬ",
					"МИ — УКРАЇНА",
				}
				local txt = slogans[((idx - 1) % #slogans) + 1]
				local bg = (idx % 2 == 0) and Color3.fromRGB(0, 87, 183) or Color3.fromRGB(255, 218, 40)
				local fg = (idx % 2 == 0) and Color3.fromRGB(255, 224, 48) or Color3.fromRGB(0, 62, 140)
				attachSign(desc, Enum.NormalId.Front, txt, bg, fg, 0.0, Enum.Font.GothamBlack, false)
				attachSign(desc, Enum.NormalId.Back, txt, bg, fg, 0.0, Enum.Font.GothamBlack, false)
			end
		end
	end
end

setupWorldSignage()

------------------------------------------------------------------------
-- WINTER SNOWFALL PARTICLE SYSTEM
------------------------------------------------------------------------
local function spawnSnowSystem()
	local snowFolder = Instance.new("Folder")
	snowFolder.Name = "WinterSnow"
	snowFolder.Parent = workspace

	local gridCoords = {
		{-90, -40}, {0, -40}, {90, -40},
		{-90, 45},  {0, 45},  {90, 45},
		{-90, 125}, {0, 125}, {90, 125},
	}

	for i, pos in ipairs(gridCoords) do
		local emitterPart = Instance.new("Part")
		emitterPart.Name = "SnowEmitter_" .. i
		emitterPart.Size = Vector3.new(95, 1, 95)
		emitterPart.CFrame = CFrame.new(pos[1], 110, pos[2])
		emitterPart.Anchored = true
		emitterPart.CanCollide = false
		emitterPart.Transparency = 1
		emitterPart.Parent = snowFolder

		local pe = Instance.new("ParticleEmitter")
		pe.Name = "Snowflakes"
		pe.Rate = 48
		pe.Lifetime = NumberRange.new(9, 14)
		pe.Speed = NumberRange.new(7, 12)
		pe.EmissionDirection = Enum.NormalId.Bottom
		pe.SpreadAngle = Vector2.new(18, 18)
		pe.Acceleration = Vector3.new(2.2, -0.5, 1.0)
		pe.Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.25),
			NumberSequenceKeypoint.new(0.5, 0.35),
			NumberSequenceKeypoint.new(1, 0.15),
		})
		pe.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.3),
			NumberSequenceKeypoint.new(0.85, 0.25),
			NumberSequenceKeypoint.new(1, 1),
		})
		pe.Color = ColorSequence.new(Color3.fromRGB(235, 244, 255))
		pe.LightEmission = 0.25
		pe.Parent = emitterPart
	end
end

spawnSnowSystem()

------------------------------------------------------------------------
-- INTERACTIVE CITIZENS (Standalone quotes + optional erika:8100 LLM)
------------------------------------------------------------------------
local CITIZEN_PROFILES = {
	{
		name = "Olena (Kyiv Student)",
		role = "University student gathered near the Independence Spire with friends",
		quote = "\"Look up at Berehynia shining above the snow — half our university walked down from Shevchenko Park tonight just to stand together and sing.\"",
	},
	{
		name = "Taras (Architect)",
		role = "Kyiv architect admiring the square from the hillside steps",
		quote = "\"From these steps you can see all of Kyiv's history in one glance: Hotel Ukraine behind us, the Conservatory on the left, and the Trade Unions clock glowing across Khreshchatyk.\"",
	},
	{
		name = "Iryna (Tea Volunteer)",
		role = "Volunteer serving hot lemon tea from the warming tent",
		quote = "\"Grab a cup of hot tea with lemon! People keep bringing thermoses and pastries from every neighborhood in Kyiv — nobody goes cold on Maidan.\"",
	},
	{
		name = "Bohdan (Bus Driver — Route 24)",
		role = "Kyivpastrans bus driver waiting at the Maidan bus stop",
		quote = "\"Route 24 has been packed all evening. Folks are coming in from Obolon, Podil, and the left bank just to walk down Khreshchatyk and join the crowd.\"",
	},
	{
		name = "Kateryna (Musician)",
		role = "Violinist from the National Music Academy (Conservatory)",
		quote = "\"Between speeches at the stage, you can hear folk songs and guitar chords echoing off the Conservatory columns. The acoustics of this square are unforgettable.\"",
	},
	{
		name = "Dmytro (Engineer)",
		role = "Software engineer holding a blue-and-yellow Ukrainian flag",
		quote = "\"It's minus four out here, but everyone is smiling, sharing scarves, and talking about the future they want to build for Ukraine.\"",
	},
}

local function queryLocalLLM(profile, playerName)
	if not USE_LOCAL_LLM then
		return nil
	end
	local headers = { ["Content-Type"] = "application/json" }
	if ERIKA_API_KEY ~= "" then
		headers["Authorization"] = "Bearer " .. ERIKA_API_KEY
	end
	local body = HttpService:JSONEncode({
		model = ERIKA_MODEL,
		max_tokens = 90,
		temperature = 0.75,
		messages = {
			{
				role = "system",
				content = "You are " .. profile.name .. ", " .. profile.role .. " at Maidan Nezalezhnosti in Kyiv during a peaceful winter evening civic gathering in 2013-2014. Respond in 1-2 warm, vivid, respectful sentences (no violence or graphic content).",
			},
			{
				role = "user",
				content = "Visitor " .. playerName .. " walks up in the snow and asks how the atmosphere on the square feels tonight.",
			},
		},
	})
	local ok, res = pcall(function()
		return HttpService:RequestAsync({
			Url = ERIKA_URL,
			Method = "POST",
			Headers = headers,
			Body = body,
		})
	end)
	if ok and res and res.Success then
		local decodedOk, decoded = pcall(function()
			return HttpService:JSONDecode(res.Body)
		end)
		if decodedOk and decoded and decoded.choices and decoded.choices[1] and decoded.choices[1].message then
			return decoded.choices[1].message.content
		end
	end
	return nil
end

local function setupInteractiveCitizens()
	local crowdFolder = workspace:FindFirstChild("Crowd")
	if not crowdFolder then return end

	local profileIdx = 1
	for _, npc in ipairs(crowdFolder:GetChildren()) do
		if npc:IsA("Model") and string.find(npc.Name, "Interactive") then
			local torso = npc:FindFirstChild("Torso")
			if torso and torso:IsA("BasePart") then
				local profile = CITIZEN_PROFILES[((profileIdx - 1) % #CITIZEN_PROFILES) + 1]
				profileIdx += 1

				local prompt = Instance.new("ProximityPrompt")
				prompt.ActionText = "Talk"
				prompt.ObjectText = profile.name
				prompt.MaxActivationDistance = 14
				prompt.HoldDuration = 0
				prompt.KeyboardKeyCode = Enum.KeyCode.E
				prompt.Parent = torso

				prompt.Triggered:Connect(function(player)
					local line = queryLocalLLM(profile, player.DisplayName) or profile.quote
					CitizenDialogueEvent:FireClient(player, profile.name, line)
				end)
			end
		end
	end
end

setupInteractiveCitizens()

------------------------------------------------------------------------
-- LIVE ANIMATIONS: Waving Ukrainian Flags, Gentle Crowd Sway, Clock
------------------------------------------------------------------------
local flagPivots = {}
local crowdHeads = {}

local crowdFolder = workspace:FindFirstChild("Crowd")
if crowdFolder then
	for _, npc in ipairs(crowdFolder:GetChildren()) do
		if npc:IsA("Model") then
			local head = npc:FindFirstChild("Head")
			if head and head:IsA("BasePart") then
				table.insert(crowdHeads, {
					part = head,
					baseCF = head.CFrame,
					phase = math.random() * math.pi * 2,
					speed = 0.8 + math.random() * 0.8,
				})
			end
			for _, child in ipairs(npc:GetChildren()) do
				if child:IsA("BasePart") and (child.Name == "FlagTop" or child.Name == "FlagBottom") then
					table.insert(flagPivots, {
						part = child,
						baseCF = child.CFrame,
						phase = math.random() * math.pi * 2,
						speed = 2.6 + math.random() * 1.4,
					})
				end
			end
		end
	end
end

-- Also animate plaza monument flags
for _, desc in ipairs(workspace:GetDescendants()) do
	if desc:IsA("BasePart") and (desc.Name == "PlazaFlagTop" or desc.Name == "PlazaFlagBottom") then
		table.insert(flagPivots, {
			part = desc,
			baseCF = desc.CFrame,
			phase = math.random() * math.pi * 2,
			speed = 2.4 + math.random() * 1.0,
		})
	end
end

local elapsed = 0
local clockAccum = 0

RunService.Heartbeat:Connect(function(dt)
	elapsed += dt
	clockAccum += dt

	-- Subtle flag flutter in the winter breeze
	for i = 1, #flagPivots do
		local f = flagPivots[i]
		local yaw = math.sin(elapsed * f.speed + f.phase) * 0.14
		local roll = math.cos(elapsed * (f.speed * 0.7) + f.phase) * 0.04
		f.part.CFrame = f.baseCF * CFrame.Angles(0, yaw, roll)
	end

	-- Gentle crowd head-turn / ambient life (throttle subset every frame)
	for i = 1, #crowdHeads do
		local h = crowdHeads[i]
		local turn = math.sin(elapsed * h.speed + h.phase) * 0.18
		local nod = math.sin(elapsed * (h.speed * 1.3) + h.phase) * 0.05
		h.part.CFrame = h.baseCF * CFrame.Angles(nod, turn, 0)
	end

	-- Update Trade Unions clock tower every 2 seconds based on Lighting.ClockTime
	if clockAccum >= 2.0 then
		clockAccum = 0
		local ct = Lighting.ClockTime
		local hours = math.floor(ct) % 24
		local mins = math.floor((ct - math.floor(ct)) * 60)
		local temp = (hours >= 10 and hours <= 16) and "-1°C" or "-4°C"
		local text = string.format("%02d:%02d\n%s  КИЇВ", hours, mins, temp)
		for _, lbl in ipairs(clockLabels) do
			lbl.Text = text
		end
	end
end)

-- Spawn players cleanly overlooking the square
Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function(char)
		task.wait(0.2)
		char:PivotTo(CFrame.new(0, 5, 58))
	end)
end)
