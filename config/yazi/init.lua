-- TermStudy · yazi
-- Clic en algo ya seleccionado = abrirlo o entrar (como un doble clic).
-- Clic derecho = menú con todas las opciones (leer, preguntar a Claude…).
function Entity:click(event, up)
	if up or event.is_middle then
		return
	end

	local hovered = cx.active.current.hovered
	local ya_seleccionado = hovered ~= nil
		and tostring(hovered.url) == tostring(self._file.url)

	ya.emit("reveal", { self._file.url })
	if event.is_right then
		if self._file.cha.is_dir then
			ya.emit("enter", {})
		else
			ya.emit("open", { interactive = true })
		end
	elseif event.is_left and ya_seleccionado then
		if self._file.cha.is_dir then
			ya.emit("enter", {})
		else
			ya.emit("open", {})
		end
	end
end

-- Botones de la cabecera (arriba a la derecha): buscar y volver a Estudio.
-- Los mismos que Ctrl+F y Ctrl+T (keymap.toml). Esc sale de una búsqueda.
local BOTONES = {
	{ texto = " 🔎 Buscar ", accion = function() ya.emit("search", { via = "fd" }) end },
	{ texto = " 🔍 En apuntes ", accion = function() ya.emit("search", { via = "rg" }) end },
	-- En Windows no hay HOME: la carpeta personal es USERPROFILE.
	{ texto = " 🏡 Estudio ", accion = function()
		ya.emit("cd", { (os.getenv("HOME") or os.getenv("USERPROFILE")) .. "/Estudio" })
	end },
}

Header:children_add(function()
	local partes = {}
	for i, b in ipairs(BOTONES) do
		partes[#partes + 1] = ui.Span(b.texto):reverse()
		if i < #BOTONES then
			partes[#partes + 1] = ui.Span(" ")
		end
	end
	partes[#partes + 1] = ui.Span(" ")
	return ui.Line(partes)
end, 500, Header.RIGHT)

function Header:click(event, up)
	if up or not event.is_left then
		return
	end
	-- Los botones van alineados a la derecha, delante del contador.
	local derecha = self:children_redraw(self.RIGHT):width()
	local x = self._area.x + self._area.w - derecha
	for _, b in ipairs(BOTONES) do
		local ancho = ui.Line(b.texto):width()
		if event.x >= x and event.x < x + ancho then
			b.accion()
			return
		end
		x = x + ancho + 1
	end
end
