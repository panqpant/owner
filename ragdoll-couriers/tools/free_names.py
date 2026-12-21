import re,sys
src=open(sys.argv[1], encoding="utf-8").read()
src=re.sub(r'--\[\[.*?\]\]','',src,flags=re.S); src=re.sub(r'--[^\n]*','',src)
src=re.sub(r'`[^`]*`',lambda m: ' '.join(re.findall(r'\{([^}]*)\}',m.group(0))),src)
src=re.sub(r'"[^"\n]*"','""',src)
kw=set("and break do else elseif end false for function if in local nil not or repeat return then true until while continue type any string number boolean export".split())
glob=set("math table string os task game workspace UDim2 UDim Vector2 Vector3 Color3 Enum Instance tostring tonumber pairs ipairs typeof print warn error select next require script setmetatable ColorSequence ColorSequenceKeypoint NumberSequence NumberSequenceKeypoint NumberRange TweenInfo CFrame RaycastParams pcall Random utf8 bit32 coroutine debug buffer Frame TextButton TextLabel Instance Player Model BasePart Seat Humanoid Attachment Beam BillboardGui GuiObject Sound RemoteEvent UICorner UIStroke UIPadding ScreenGui ImageLabel ParticleEmitter Context UIScale".split())
declared=set(re.findall(r'function\s+(\w+)',src))
for m in re.findall(r'local\s+([^=\n]+?)=',src):
    for n in m.split(','):
        n=n.strip().split(':')[0].strip()
        if re.match(r'^\w+$',n): declared.add(n)
for m in re.findall(r'local\s+(\w+)\s*$',src,flags=re.M): declared.add(m)
for m in re.findall(r'function\s*[\w.:]*\s*\(([^)]*)\)',src):
    for n in m.split(','):
        n=n.strip().split(':')[0].strip()
        if n: declared.add(n)
for m in re.findall(r'for\s+([\w\s,]+?)\s+in',src):
    for n in m.split(','): declared.add(n.strip())
for m in re.findall(r'for\s+(\w+)\s*=',src): declared.add(m)
used=set(re.findall(r'(?<![\.\:\w])([A-Za-z_]\w*)',src))
keys=set(re.findall(r'[{,(]\s*([A-Za-z_]\w*)\s*=(?!=)',src))|set(re.findall(r'^\s*([A-Za-z_]\w*)\s*=(?!=)',src,flags=re.M))
print(sorted(f for f in used-declared-kw-glob if f not in keys))
