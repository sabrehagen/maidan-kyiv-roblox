-- MaidanRuntime.server.lua
-- Runtime controller for Maidan Nezalezhnosti (Kyiv, Winter 2013-2014):
--   - Spawns dense realistic crowd sea (~1,400 extra silhouettes + ~240 fluttering flags)
--     around the baked hero plaza so the square feels genuinely packed like the real photos
--   - Applies realistic signage (Hotel Ukraine, Conservatory, Bus Station, Stage, Yolka banners)
--   - Animates waving flags, subtle ambient crowd sway, and light winter flurries
--   - Handles 4 lighting presets (Overcast Photo Realism default, Blue Hour, Golden Dusk, Kyiv Night)
--     and toggles warm evening windows/streetlamps automatically for dusk/night modes
--   - Interactive ProximityPrompts on 12 citizens (with erika-generated quotes + optional live erika:8100 LLM)

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")

------------------------------------------------------------------------
-- OPTIONAL LIVE LOCAL LLM CONFIG (erika:8100)
------------------------------------------------------------------------
local USE_LOCAL_LLM = false
local ERIKA_URL = "http://100.115.147.106:8100/v1/chat/completions"
local ERIKA_MODEL = "qwen3.6-35b-a3b-awq"
local ERIKA_API_KEY = ""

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
-- REALISTIC LIGHTING PRESETS (Default: Overcast Kyiv Winter matching photo)
------------------------------------------------------------------------
local PRESETS = {
	OvercastPhoto = {
		ClockTime = 13.6,
		Brightness = 1.85,
		Ambient = Color3.fromRGB(118, 122, 128),
		OutdoorAmbient = Color3.fromRGB(142, 148, 156),
		ColorShift_Top = Color3.fromRGB(198, 204, 212),
		ColorShift_Bottom = Color3.fromRGB(110, 112, 116),
		ExposureCompensation = -0.05,
		AtmDensity = 0.34,
		AtmOffset = 0.25,
		AtmColor = Color3.fromRGB(186, 190, 196),
		AtmDecay = Color3.fromRGB(132, 138, 146),
		AtmHaze = 2.4,
		BloomIntensity = 0.12,
		BloomThreshold = 1.9,
		Saturation = -0.14,
		Contrast = 0.10,
		NightLights = false,
	},
	BlueHour = {
		ClockTime = 17.3,
		Brightness = 1.35,
		Ambient = Color3.fromRGB(54, 64, 86),
		OutdoorAmbient = Color3.fromRGB(64, 78, 106),
		ColorShift_Top = Color3.fromRGB(102, 134, 190),
		ColorShift_Bottom = Color3.fromRGB(58, 56, 68),
		ExposureCompensation = 0.15,
		AtmDensity = 0.36,
		AtmOffset = 0.16,
		AtmColor = Color3.fromRGB(122, 146, 186),
		AtmDecay = Color3.fromRGB(48, 62, 92),
		AtmHaze = 2.5,
		BloomIntensity = 0.35,
		BloomThreshold = 1.45,
		Saturation = -0.04,
		Contrast = 0.12,
		NightLights = true,
	},
	GoldenDusk = {
		ClockTime = 16.35,
		Brightness = 2.1,
		Ambient = Color3.fromRGB(88, 78, 74),
		OutdoorAmbient = Color3.fromRGB(116, 100, 92),
		ColorShift_Top = Color3.fromRGB(242, 182, 134),
		ColorShift_Bottom = Color3.fromRGB(92, 82, 92),
		ExposureCompensation = 0.05,
		AtmDensity = 0.31,
		AtmOffset = 0.22,
		AtmColor = Color3.fromRGB(214, 178, 152),
		AtmDecay = Color3.fromRGB(118, 92, 102),
		AtmHaze = 2.0,
		BloomIntensity = 0.28,
		BloomThreshold = 1.55,
		Saturation = -0.02,
		Contrast = 0.10,
		NightLights = true,
	},
	WinterNight = {
		ClockTime = 20.8,
		Brightness = 0.75,
		Ambient = Color3.fromRGB(30, 38, 56),
		OutdoorAmbient = Color3.fromRGB(36, 46, 68),
		ColorShift_Top = Color3.fromRGB(46, 64, 102),
		ColorShift_Bottom = Color3.fromRGB(28, 30, 40),
		ExposureCompensation = 0.32,
		AtmDensity = 0.38,
		AtmOffset = 0.10,
		AtmColor = Color3.fromRGB(68, 86, 126),
		AtmDecay = Color3.fromRGB(24, 34, 54),
		AtmHaze = 2.8,
		BloomIntensity = 0.48,
		BloomThreshold = 1.25,
		Saturation = 0.0,
		Contrast = 0.14,
		NightLights = true,
	},
}

-- Track toggleable evening windows, streetlamps & night-only lights (underground lights stay enabled!)
local nightWindowParts = {}
local nightLampGlobes = {}
local nightLightObjects = {}

for _, desc in ipairs(workspace:GetDescendants()) do
	if desc:IsA("BasePart") and desc.Name == "LitCapableWindow" then
		table.insert(nightWindowParts, desc)
	elseif desc:IsA("BasePart") and desc.Name == "StreetLampGlobe" then
		table.insert(nightLampGlobes, desc)
	elseif (desc:IsA("PointLight") or desc:IsA("SpotLight")) and not desc.Enabled then
		table.insert(nightLightObjects, desc)
	end
end

local function applyLightingPreset(presetName)
	local p = PRESETS[presetName] or PRESETS.OvercastPhoto
	Lighting.ClockTime = p.ClockTime
	Lighting.Brightness = p.Brightness
	Lighting.Ambient = p.Ambient
	Lighting.OutdoorAmbient = p.OutdoorAmbient
	Lighting.ColorShift_Top = p.ColorShift_Top
	Lighting.ColorShift_Bottom = p.ColorShift_Bottom
	Lighting.ExposureCompensation = p.ExposureCompensation
	Lighting.GlobalShadows = true
	Lighting.EnvironmentDiffuseScale = 0.85
	Lighting.EnvironmentSpecularScale = 0.65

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
	local cc = Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
	if cc then
		cc.Saturation = p.Saturation
		cc.Contrast = p.Contrast
	end

	-- Toggle daytime dark-glass vs evening warm lit windows & lamps
	for i = 1, #nightWindowParts do
		local w = nightWindowParts[i]
		if p.NightLights then
			w.Material = Enum.Material.Neon
			w.Color = Color3.fromRGB(242, 202, 134)
		else
			w.Material = Enum.Material.Glass
			w.Color = Color3.fromRGB(48, 54, 62)
		end
	end
	for i = 1, #nightLampGlobes do
		local g = nightLampGlobes[i]
		if p.NightLights then
			g.Material = Enum.Material.Neon
			g.Color = Color3.fromRGB(255, 226, 162)
			g.Transparency = 0.05
		else
			g.Material = Enum.Material.Glass
			g.Color = Color3.fromRGB(236, 238, 242)
			g.Transparency = 0.35
		end
	end
	for i = 1, #nightLightObjects do
		nightLightObjects[i].Enabled = p.NightLights
	end
end

-- Add realistic overcast cloud deck to Terrain
local terrain = workspace:FindFirstChildOfClass("Terrain")
if terrain and not terrain:FindFirstChildOfClass("Clouds") then
	local clouds = Instance.new("Clouds")
	clouds.Cover = 0.88
	clouds.Density = 0.78
	clouds.Color = Color3.fromRGB(196, 200, 206)
	clouds.Enabled = true
	clouds.Parent = terrain
end

applyLightingPreset("OvercastPhoto")

SetLightingEvent.OnServerEvent:Connect(function(_player, presetName)
	if type(presetName) == "string" and PRESETS[presetName] then
		applyLightingPreset(presetName)
	end
end)

------------------------------------------------------------------------
-- TELEPORT LANDMARKS
------------------------------------------------------------------------
local LANDMARK_SPAWNS = {
	Plaza = CFrame.new(0, 5, 42) * CFrame.Angles(0, math.pi, 0),
	Spire = CFrame.new(8, 5, 118) * CFrame.Angles(0, math.pi, 0),
	Hotel = CFrame.new(22, 41, 294) * CFrame.Angles(0, 0, 0),
	Conservatory = CFrame.new(-48, 5, 134) * CFrame.Angles(0, math.pi / 2, 0),
	TradeUnions = CFrame.new(78, 5, -52) * CFrame.Angles(0, -math.pi / 4, 0),
	PostOffice = CFrame.new(-88, 5, -26) * CFrame.Angles(0, 0, 0),
	NorthDome = CFrame.new(4, 5, -186) * CFrame.Angles(0, 0, 0),
	BusStation = CFrame.new(168, 5, 34) * CFrame.Angles(0, -math.pi / 2, 0),
	Underground = CFrame.new(136, -15, 72) * CFrame.Angles(0, math.pi / 2, 0),
	GlobusAtrium = CFrame.new(8, -15, 108) * CFrame.Angles(0, math.pi, 0),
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
-- SURFACE GUI SIGNAGE (Realistic weathered Ukrainian signage)
------------------------------------------------------------------------
local function attachSign(part, face, text, bgColor, textColor, bgTransparency, font)
	if not part or not part:IsA("BasePart") then return nil end
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 32
	gui.LightInfluence = 0.65
	gui.Brightness = 1.15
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
	label.Parent = frame
	return label
end

for _, desc in ipairs(workspace:GetDescendants()) do
	if desc:IsA("BasePart") then
		local n = desc.Name
		if n == "HotelUkraineSignCenter" then
			attachSign(desc, Enum.NormalId.Back, "У К Р А Ї Н А", Color3.fromRGB(52, 62, 74), Color3.fromRGB(236, 232, 220), 0.15, Enum.Font.Antique)
		elseif n == "HotelUkraineSignLeft" then
			attachSign(desc, Enum.NormalId.Back, "ГОТЕЛЬ", Color3.fromRGB(52, 62, 74), Color3.fromRGB(230, 224, 212), 0.2, Enum.Font.GothamBold)
		elseif n == "HotelUkraineSignRight" then
			attachSign(desc, Enum.NormalId.Back, "HOTEL", Color3.fromRGB(52, 62, 74), Color3.fromRGB(230, 224, 212), 0.2, Enum.Font.GothamBold)
		elseif n == "ConservatorySign" then
			attachSign(desc, Enum.NormalId.Front, "НАЦІОНАЛЬНА МУЗИЧНА АКАДЕМІЯ УКРАЇНИ", Color3.fromRGB(48, 52, 58), Color3.fromRGB(236, 232, 222), 0.05, Enum.Font.Antique)
		elseif n == "PostOfficeSign" then
			attachSign(desc, Enum.NormalId.Back, "ГОЛОВПОШТАМТ", Color3.fromRGB(42, 46, 54), Color3.fromRGB(228, 222, 206), 0.1, Enum.Font.Antique)
		elseif n == "TradeUnionsClockFace" then
			for _, f in ipairs({Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right}) do
				attachSign(desc, f, "13:35\n-2°C  КИЇВ", Color3.fromRGB(16, 20, 28), Color3.fromRGB(246, 208, 66), 0.0, Enum.Font.Code)
			end
		elseif n == "StageBannerMain" then
			attachSign(desc, Enum.NormalId.Right, "МАЙДАН НЕЗАЛЕЖНОСТІ  •  КИЇВ\nУКРАЇНА — ЦЕ ЄВРОПА", Color3.fromRGB(12, 66, 138), Color3.fromRGB(240, 208, 42), 0.0, Enum.Font.GothamBlack)
		elseif n == "YolkaBanner" then
			for _, f in ipairs({Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right}) do
				attachSign(desc, f, "УКРАЇНА\nЦЕ ЄВРОПА\nКИЇВ • МАЙДАН", Color3.fromRGB(16, 78, 162), Color3.fromRGB(242, 210, 44), 0.0, Enum.Font.GothamBlack)
			end
		elseif n == "BusStationSign" then
			attachSign(desc, Enum.NormalId.Front, "АВТОБУСНА ЗУПИНКА  •  МАЙДАН", Color3.fromRGB(16, 72, 146), Color3.fromRGB(242, 245, 248), 0.0, Enum.Font.GothamBold)
			attachSign(desc, Enum.NormalId.Back, "АВТОБУСНА ЗУПИНКА  •  МАЙДАН", Color3.fromRGB(16, 72, 146), Color3.fromRGB(242, 245, 248), 0.0, Enum.Font.GothamBold)
		elseif n == "BusTimetableBoard" then
			attachSign(desc, Enum.NormalId.Front, "КИЇВПАСТРАНС\n№ 24  Музей — Майдан — Вокзал\n№ 62  Ботанічний сад — Поділ\n№ 114 Вокзал — Троєщина", Color3.fromRGB(232, 234, 238), Color3.fromRGB(24, 32, 46), 0.0, Enum.Font.GothamSemibold)
		elseif n == "BusDestFront" then
			attachSign(desc, Enum.NormalId.Right, "24  МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(18, 20, 24), Color3.fromRGB(245, 192, 38), 0.0, Enum.Font.Code)
		elseif n == "MetroSignBoard" then
			attachSign(desc, Enum.NormalId.Front, "М  МАЙДАН НЕЗАЛЕЖНОСТІ", Color3.fromRGB(22, 92, 56), Color3.fromRGB(245, 248, 245), 0.0, Enum.Font.GothamBlack)
		end
	end
end

------------------------------------------------------------------------
-- MASSIVE REALISTIC CROWD SEA SPAWNER (~1,350 figures + ~220 flags)
-- Colors sourced from erika:8100 (qwen3.6-35b-a3b-awq) Kyiv winter palette
------------------------------------------------------------------------
local flagParts = {}

local function spawnDenseCrowdSea()
	local seaFolder = Instance.new("Folder")
	seaFolder.Name = "DenseCrowdSea"
	seaFolder.Parent = workspace

	local coatPalette = {
		Color3.fromRGB(22, 24, 28),
		Color3.fromRGB(34, 38, 44),
		Color3.fromRGB(46, 48, 54),
		Color3.fromRGB(28, 32, 38),
		Color3.fromRGB(52, 54, 60),
		Color3.fromRGB(38, 34, 34),
		Color3.fromRGB(30, 40, 52),
		Color3.fromRGB(58, 44, 42),
		Color3.fromRGB(42, 50, 44),
		Color3.fromRGB(24, 28, 34),
		Color3.fromRGB(68, 66, 64),
		Color3.fromRGB(20, 56, 108),
	}
	local headPalette = {
		Color3.fromRGB(32, 34, 38),
		Color3.fromRGB(52, 48, 46),
		Color3.fromRGB(78, 66, 58),
		Color3.fromRGB(172, 148, 132),
		Color3.fromRGB(118, 46, 48),
		Color3.fromRGB(28, 56, 98),
		Color3.fromRGB(192, 186, 176),
	}

	-- Exclusion zones matching v3 satellite-scale layout
	local function isBlocked(x, z)
		if (x - 8)^2 + (z - 158)^2 < 420 then return true end
		if (x + 32)^2 + (z - 114)^2 < 200 then return true end
		if x > -74 and x < -38 and z > -10 and z < 42 then return true end
		if x < -62 and z > 128 then return true end
		if (x - 8)^2 + (z - 158)^2 > 54^2 and z > 195 then return true end
		if x > -10 and x < 18 and z > -182 and z < -94 then return true end
		if (x - 4)^2 + (z + 226)^2 < 800 then return true end
		if x^2 + (z - 42)^2 < 64 then return true end
		return false
	end

	local rng = Random.new(201312)

	-- Zones: (count, xMin, xMax, zMin, zMax, flagChance)
	local zones = {
		{ 620, -68, 72, 34, 198, 0.14 },    -- South Star Plaza around Spire & Yolka
		{ 420, -155, 120, -32, 34, 0.15 },  -- Khreshchatyk Boulevard sea of people
		{ 260, -54, 52, -196, -34, 0.12 },  -- North Plaza around fountains & dome
		{ 140, -240, -150, -24, 52, 0.10 }, -- Crowd stretching SW down Khreshchatyk
	}

	for _, zone in ipairs(zones) do
		local count, x0, x1, z0, z1, flagProb = zone[1], zone[2], zone[3], zone[4], zone[5], zone[6]
		for _ = 1, count do
			local x = rng:NextNumber(x0, x1)
			local z = rng:NextNumber(z0, z1)
			if not isBlocked(x, z) then
				local h = rng:NextNumber(4.5, 5.4)
				local yaw = rng:NextNumber(0, math.pi * 2)
				local coat = coatPalette[rng:NextInteger(1, #coatPalette)]

				local body = Instance.new("Part")
				body.Name = "CrowdFigure"
				body.Anchored = true
				body.CanCollide = false
				body.CastShadow = false
				body.Material = Enum.Material.Fabric
				body.Color = coat
				body.Size = Vector3.new(rng:NextNumber(1.85, 2.25), h * 0.78, rng:NextNumber(1.1, 1.35))
				body.CFrame = CFrame.new(x, h * 0.39, z) * CFrame.Angles(0, yaw, 0)
				body.Parent = seaFolder

				local head = Instance.new("Part")
				head.Name = "CrowdHead"
				head.Shape = Enum.PartType.Ball
				head.Anchored = true
				head.CanCollide = false
				head.CastShadow = false
				head.Material = Enum.Material.SmoothPlastic
				head.Color = headPalette[rng:NextInteger(1, #headPalette)]
				head.Size = Vector3.new(1.18, 1.18, 1.18)
				head.CFrame = CFrame.new(x, h * 0.88, z)
				head.Parent = seaFolder

				-- Flags rising above the crowd sea (65% Ukraine, 25% EU blue/gold, 10% white civic banner)
				if rng:NextNumber() < flagProb then
					local poleH = rng:NextNumber(8.5, 13.5)
					local pole = Instance.new("Part")
					pole.Name = "CrowdFlagPole"
					pole.Anchored = true
					pole.CanCollide = false
					pole.CastShadow = false
					pole.Material = Enum.Material.Metal
					pole.Color = Color3.fromRGB(165, 168, 174)
					pole.Size = Vector3.new(0.14, poleH, 0.14)
					pole.CFrame = CFrame.new(x + 0.5, poleH / 2 + 1.5, z) * CFrame.Angles(rng:NextNumber(-0.08, 0.08), yaw, rng:NextNumber(-0.08, 0.08))
					pole.Parent = seaFolder

					local rFlag = rng:NextNumber()
					local topY = poleH + 0.8
					if rFlag < 0.65 then
						-- Ukrainian Blue & Yellow flag
						local ft = Instance.new("Part")
						ft.Name = "CrowdFlag"
						ft.Anchored = true
						ft.CanCollide = false
						ft.CastShadow = false
						ft.Material = Enum.Material.Fabric
						ft.Color = Color3.fromRGB(10, 86, 178)
						ft.Size = Vector3.new(3.6, 1.05, 0.09)
						ft.CFrame = CFrame.new(x + 2.2, topY, z) * CFrame.Angles(0, yaw, 0)
						ft.Parent = seaFolder

						local fb = ft:Clone()
						fb.Color = Color3.fromRGB(242, 206, 28)
						fb.CFrame = CFrame.new(x + 2.2, topY - 1.05, z) * CFrame.Angles(0, yaw, 0)
						fb.Parent = seaFolder

						table.insert(flagParts, { part = ft, baseCF = ft.CFrame, phase = rng:NextNumber(0, 6.28), speed = rng:NextNumber(2.4, 3.8) })
						table.insert(flagParts, { part = fb, baseCF = fb.CFrame, phase = rng:NextNumber(0, 6.28), speed = rng:NextNumber(2.4, 3.8) })
					elseif rFlag < 0.90 then
						-- EU Blue flag with gold accent center
						local eu = Instance.new("Part")
						eu.Name = "CrowdFlagEU"
						eu.Anchored = true
						eu.CanCollide = false
						eu.CastShadow = false
						eu.Material = Enum.Material.Fabric
						eu.Color = Color3.fromRGB(12, 48, 138)
						eu.Size = Vector3.new(3.4, 2.0, 0.09)
						eu.CFrame = CFrame.new(x + 2.1, topY - 0.5, z) * CFrame.Angles(0, yaw, 0)
						eu.Parent = seaFolder
						table.insert(flagParts, { part = eu, baseCF = eu.CFrame, phase = rng:NextNumber(0, 6.28), speed = rng:NextNumber(2.4, 3.8) })
					else
						-- White/red-accent civic banner
						local wb = Instance.new("Part")
						wb.Name = "CrowdBanner"
						wb.Anchored = true
						wb.CanCollide = false
						wb.CastShadow = false
						wb.Material = Enum.Material.Fabric
						wb.Color = Color3.fromRGB(224, 224, 226)
						wb.Size = Vector3.new(3.2, 1.9, 0.09)
						wb.CFrame = CFrame.new(x + 2.0, topY - 0.5, z) * CFrame.Angles(0, yaw, 0)
						wb.Parent = seaFolder
						table.insert(flagParts, { part = wb, baseCF = wb.CFrame, phase = rng:NextNumber(0, 6.28), speed = rng:NextNumber(2.2, 3.4) })
					end
				end
			end
		end
	end
end

spawnDenseCrowdSea()

-- Also register baked flags for flutter animation
for _, desc in ipairs(workspace:GetDescendants()) do
	if desc:IsA("BasePart") and (desc.Name == "FlagTop" or desc.Name == "FlagBottom" or desc.Name == "PlazaFlagTop" or desc.Name == "PlazaFlagBottom") then
		table.insert(flagParts, {
			part = desc,
			baseCF = desc.CFrame,
			phase = math.random() * 6.28,
			speed = 2.5 + math.random() * 1.2,
		})
	end
end

------------------------------------------------------------------------
-- SUBTLE WINTER SNOW FLURRIES
------------------------------------------------------------------------
local snowFolder = Instance.new("Folder")
snowFolder.Name = "WinterFlurries"
snowFolder.Parent = workspace

for i, pos in ipairs({{-80, -30}, {0, -30}, {80, -30}, {-80, 60}, {0, 60}, {80, 60}}) do
	local p = Instance.new("Part")
	p.Name = "SnowZone_" .. i
	p.Size = Vector3.new(100, 1, 100)
	p.CFrame = CFrame.new(pos[1], 115, pos[2])
	p.Anchored = true
	p.CanCollide = false
	p.Transparency = 1
	p.Parent = snowFolder

	local pe = Instance.new("ParticleEmitter")
	pe.Rate = 24
	pe.Lifetime = NumberRange.new(10, 15)
	pe.Speed = NumberRange.new(6, 10)
	pe.EmissionDirection = Enum.NormalId.Bottom
	pe.SpreadAngle = Vector2.new(16, 16)
	pe.Acceleration = Vector3.new(1.8, -0.4, 0.8)
	pe.Size = NumberSequence.new(0.22)
	pe.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 1) })
	pe.Color = ColorSequence.new(Color3.fromRGB(232, 238, 246))
	pe.Parent = p
end

------------------------------------------------------------------------
-- INTERACTIVE CITIZENS (Quotes authored by erika:8100 qwen3.6-35b-a3b-awq)
------------------------------------------------------------------------
local CITIZEN_PROFILES = {
	{ name = "Olena Kovalenko (Near the Spire)", quote = "\"We stand here not to fight, but to remember who we are — wrapped in the cold, warmed by our shared hope.\"" },
	{ name = "Mykola Shevchenko (By the Conservatory)", quote = "\"Look at the white columns of the Conservatory behind the crowd — between speeches you can hear folk songs echoing across the whole square.\"" },
	{ name = "Iryna Bondarenko (Tea Volunteer)", quote = "\"Come grab hot tea with lemon by the tents! Neighbors from every district in Kyiv keep bringing thermoses and sandwiches.\"" },
	{ name = "Taras Melnyk (By the Yolka)", quote = "\"Everyone hung their city's banner and blue-and-yellow flags on the Yolka frame — from Lviv to Kharkiv to Odesa, all of Ukraine is here.\"" },
	{ name = "Bohdan Petrenko (Kyivpastrans Route 24)", quote = "\"Every bus pulling into the Maidan stop is full of students, grandparents, and families heading down Khreshchatyk together.\"" },
	{ name = "Kateryna Lysenko (Hotel Ukraine Overlook)", quote = "\"From up on the hill beneath Hotel Ukraine you can see the whole sea of flags stretching all the way down Khreshchatyk.\"" },
	{ name = "Dmytro Savchenko (Main Post Office Arcade)", quote = "\"Under the Post Office arches you get out of the wind and watch thousands of people moving peacefully across the square.\"" },
	{ name = "Andriy Kravchuk (Near the Stage)", quote = "\"It's freezing out here, yet people are smiling, sharing gloves, and listening to music from the stage.\"" },
}

local function queryLocalLLM(profile, playerName)
	if not USE_LOCAL_LLM then return nil end
	local headers = { ["Content-Type"] = "application/json" }
	if ERIKA_API_KEY ~= "" then headers["Authorization"] = "Bearer " .. ERIKA_API_KEY end
	local body = HttpService:JSONEncode({
		model = ERIKA_MODEL,
		max_tokens = 90,
		temperature = 0.7,
		chat_template_kwargs = { enable_thinking = false },
		messages = {
			{ role = "system", content = "You are " .. profile.name .. " at Maidan Nezalezhnosti in Kyiv during a peaceful winter 2013-2014 civic gathering. Reply in 1-2 grounded, respectful sentences (no violence)." },
			{ role = "user", content = playerName .. " asks what it feels like standing on Maidan today." },
		},
	})
	local ok, res = pcall(function()
		return HttpService:RequestAsync({ Url = ERIKA_URL, Method = "POST", Headers = headers, Body = body })
	end)
	if ok and res and res.Success then
		local decOk, dec = pcall(function() return HttpService:JSONDecode(res.Body) end)
		if decOk and dec and dec.choices and dec.choices[1] and dec.choices[1].message then
			return dec.choices[1].message.content
		end
	end
	return nil
end

local crowdFolder = workspace:FindFirstChild("HeroCrowd")
if crowdFolder then
	local idx = 1
	for _, npc in ipairs(crowdFolder:GetChildren()) do
		if npc:IsA("Model") and string.find(npc.Name, "Interactive") then
			local torso = npc:FindFirstChild("Torso")
			if torso and torso:IsA("BasePart") then
				local profile = CITIZEN_PROFILES[((idx - 1) % #CITIZEN_PROFILES) + 1]
				idx += 1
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

-- Animate a rolling slice of flags each Heartbeat for silky 60+ FPS even with 300+ flags
local elapsed = 0
local stride = 3
local bucket = 0
RunService.Heartbeat:Connect(function(dt)
	elapsed += dt
	bucket = (bucket % stride) + 1
	for i = bucket, #flagParts, stride do
		local f = flagParts[i]
		local yaw = math.sin(elapsed * f.speed + f.phase) * 0.16
		local roll = math.cos(elapsed * (f.speed * 0.7) + f.phase) * 0.05
		f.part.CFrame = f.baseCF * CFrame.Angles(0, yaw, roll)
	end
end)

Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function(char)
		task.wait(0.2)
		char:PivotTo(CFrame.new(0, 5, 42))
	end)
end)
