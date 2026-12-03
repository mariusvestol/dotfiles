local function toggle_split()
  local windows = {}
  for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
    local buf = vim.api.nvim_win_get_buf(win)
    if vim.api.nvim_win_get_config(win).relative == "" and vim.bo[buf].buftype == "" then
      table.insert(windows, win)
    end
  end

  -- File panes only: keep the explorer, Git graph and popup windows intact.
  if #windows == 0 or vim.api.nvim_win_get_config(0).relative ~= "" then
    return
  end
  local target = vim.api.nvim_get_current_win()
  if not vim.tbl_contains(windows, target) then
    local previous = vim.fn.win_getid(vim.fn.winnr("#"))
    target = vim.tbl_contains(windows, previous) and previous or windows[#windows]
  end
  vim.api.nvim_set_current_win(target)

  if #windows == 1 then
    vim.cmd("rightbelow vsplit")
  else
    local remaining = windows[1] == target and windows[2] or windows[1]
    -- Hide the buffer without saving or discarding any unsaved changes.
    vim.cmd("hide")
    vim.api.nvim_set_current_win(remaining)
  end
end

vim.keymap.set({ "n", "i" }, "<C-d>", toggle_split, { desc = "Toggle side-by-side file panes" })
