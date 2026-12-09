-- dump_rigs.luau  -  READ ONLY. Lists everything needed to rebuild R6 rigs in Blender.
-- Run in Studio (Edit) through the Studio MCP's execute_luau. It changes nothing.
-- Set FOLDER to where the rigs live. Returns JSON: one entry per rig Model.
local FOLDER = game:GetService("ReplicatedStorage"):FindFirstChild("rig")
local HttpService = game:GetService("HttpService")

local function id(s)            -- "rbxassetid://123", "http://www.roblox.com/asset/?id=123" -> "123"
	if not s or s == "" then return nil end
	return string.match(s, "(%d+)%s*$") or string.match(s, "id=(%d+)")
end
local function comps(cf)        -- CFrame -> 12 numbers (x, y, z, R00..R22)
	local t = { cf:GetComponents() }
	for i, v in ipairs(t) do t[i] = math.floor(v * 10000 + 0.5) / 10000 end
	return t
end
local function rgb(c) return { math.floor(c.R * 255 + 0.5), math.floor(c.G * 255 + 0.5), math.floor(c.B * 255 + 0.5) } end

local out = {}
for _, rig in ipairs(FOLDER and FOLDER:GetChildren() or {}) do
	if rig:IsA("Model") and rig:FindFirstChild("Head") and rig:FindFirstChild("Torso") then
		local head = rig.Head
		local e = { name = rig.Name, rigType = "R6", skin = rgb(head.Color), accessories = {} }
		local shirt, pants = rig:FindFirstChildOfClass("Shirt"), rig:FindFirstChildOfClass("Pants")
		e.shirt = shirt and id(shirt.ShirtTemplate); e.pants = pants and id(pants.PantsTemplate)
		local sm = head:FindFirstChildOfClass("SpecialMesh")
		if head:IsA("MeshPart") then
			e.head = { mesh = id(head.MeshId), texture = id(head.TextureID) }
		elseif sm then
			e.head = { mesh = id(sm.MeshId), texture = id(sm.TextureId), scale = { sm.Scale.X, sm.Scale.Y, sm.Scale.Z } }
		end
		local face = head:FindFirstChildOfClass("Decal"); e.face = face and id(face.Texture)
		for _, acc in ipairs(rig:GetChildren()) do
			if acc:IsA("Accessory") then
				local h = acc:FindFirstChild("Handle")
				if h then
					local weld = h:FindFirstChildOfClass("Weld") or h:FindFirstChildOfClass("WeldConstraint") or h:FindFirstChildOfClass("Motor6D")
					local part = weld and (weld.Part1 ~= h and weld.Part1 or weld.Part0) or head
					local a = { name = acc.Name, part = part and part.Name or "Head", rel = comps((part or head).CFrame:ToObjectSpace(h.CFrame)) }
					local hm = h:FindFirstChildOfClass("SpecialMesh")
					if h:IsA("MeshPart") then
						a.mesh = id(h.MeshId); a.texture = id(h.TextureID)
						local ms = h.MeshSize
						a.scale = { h.Size.X / math.max(ms.X, 1e-6), h.Size.Y / math.max(ms.Y, 1e-6), h.Size.Z / math.max(ms.Z, 1e-6) }
					elseif hm then
						a.mesh = id(hm.MeshId); a.texture = id(hm.TextureId); a.scale = { hm.Scale.X, hm.Scale.Y, hm.Scale.Z }
					end
					table.insert(e.accessories, a)
				end
			end
		end
		table.insert(out, e)
	end
end
return HttpService:JSONEncode(out)
