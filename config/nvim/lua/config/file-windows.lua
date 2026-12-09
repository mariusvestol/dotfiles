local M = {}

local function is_file_window(win)
  return win and vim.api.nvim_win_is_valid(win)
    and vim.api.nvim_win_get_tabpage(win) == vim.api.nvim_get_current_tabpage()
    and vim.api.nvim_win_get_config(win).relative == ""
    and vim.bo[vim.api.nvim_win_get_buf(win)].buftype == ""
end

function M.get()
  local current = vim.api.nvim_get_current_win()
  if is_file_window(current) then
    return current
  end
  if is_file_window(vim.t.last_file_window) then
    return vim.t.last_file_window
  end
  for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
    if is_file_window(win) then
      return win
    end
  end
end

function M.setup()
  local function remember()
    local win = vim.api.nvim_get_current_win()
    if is_file_window(win) then
      vim.t.last_file_window = win
    end
  end
  -- Record the file pane before focus moves into the explorer or a picker.
  vim.api.nvim_create_autocmd("WinLeave", {
    group = vim.api.nvim_create_augroup("RememberFileWindow", { clear = true }),
    callback = remember,
  })
  remember()
end

function M.open_tree_node()
  local api = require("nvim-tree.api")
  local node = api.tree.get_node_under_cursor()
  if not node then
    return
  end
  local target = M.get()
  if node.nodes or node.name == ".." or not target then
    api.node.open.edit(node)
    return
  end
  vim.api.nvim_set_current_win(target)
  if vim.api.nvim_buf_get_name(0) ~= node.absolute_path then
    -- Keep changes in the previous buffer, and open here even if another
    -- pane already displays the selected file.
    vim.cmd("hide edit " .. vim.fn.fnameescape(node.absolute_path))
  end
end

return M
