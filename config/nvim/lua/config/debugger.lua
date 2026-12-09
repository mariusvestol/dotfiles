local M = {}

function M.active()
  return vim.fn.exists(":Break") == 2 and vim.fn.exists(":Clear") == 2
    and vim.fn.exists("*TermDebugSendCommand") == 1
end

local function signs(buf, line)
  local placed = vim.fn.sign_getplaced(buf, { group = "TermDebug", lnum = line })
  return placed[1] and placed[1].signs or {}
end

local function has_breakpoint(buf, line)
  for _, sign in ipairs(signs(buf, line)) do
    if sign.name:match("^debugBreakpoint") then return true end
  end
  return false
end

-- Render native GDB signs separately from diagnostics, including when both
-- occupy the same source line. Termdebug still owns the actual breakpoints.
function M.sign()
  if vim.v.virtnum ~= 0 then return "  " end
  local breakpoint, current = false, false
  for _, sign in ipairs(signs(vim.api.nvim_get_current_buf(), vim.v.lnum)) do
    breakpoint = breakpoint or sign.name:match("^debugBreakpoint") ~= nil
    current = current or sign.name == "debugPC"
  end
  return (breakpoint and "%#DiagnosticSignError#●" or "%#SignColumn# ")
    .. (current and "%#DiagnosticSignInfo#▶" or " ") .. "%*"
end

function M.click(_, clicks, button)
  if button ~= "l" or clicks ~= 1 or not M.active() then return end
  local mouse = vim.fn.getmousepos()
  if mouse.winid == 0 or mouse.line == 0 or not vim.api.nvim_win_is_valid(mouse.winid) then return end
  local buf = vim.api.nvim_win_get_buf(mouse.winid)
  if vim.bo[buf].buftype ~= "" or vim.api.nvim_buf_get_name(buf) == "" then return end

  -- Use the clicked pane, even if another pane has focus. Preserve its cursor
  -- and scroll position, just as clicking a breakpoint in a graphical editor.
  vim.api.nvim_win_call(mouse.winid, function()
    local view = vim.fn.winsaveview()
    local ok, err = pcall(function()
      vim.api.nvim_win_set_cursor(mouse.winid, { mouse.line, 0 })
      vim.cmd(has_breakpoint(buf, mouse.line) and "Clear" or "Break")
    end)
    vim.fn.winrestview(view)
    if not ok then vim.notify(tostring(err), vim.log.levels.ERROR) end
  end)
end

function M.setup()
  -- Termdebug ships with Neovim. Loading it makes :Termdebug available without
  -- starting GDB or changing existing keyboard/mouse mappings.
  vim.g.termdebug_config = vim.tbl_extend("keep", vim.g.termdebug_config or {}, {
    map_K = 0,
    popup = 0,
  })
  vim.cmd("packadd termdebug")
  _G.NvimBreakpointClick = M.click
  _G.NvimBreakpointSign = M.sign
end

return M
