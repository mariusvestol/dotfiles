return {
  {
    "nvim-telescope/telescope.nvim",
    -- Keep versions compatible with the installed Neovim 0.9.5.
    tag = "0.1.8",
    pin = true,
    cmd = "Telescope",
    dependencies = {
      { "nvim-lua/plenary.nvim", tag = "v0.1.4", pin = true },
      { "nvim-telescope/telescope-fzf-native.nvim", build = "make", pin = true },
    },
    keys = {
      {
        "<C-p>",
        function() require("telescope.builtin").find_files() end,
        mode = { "n", "i" },
        desc = "Find files",
      },
      {
        "<C-g>",
        function() require("telescope.builtin").live_grep() end,
        mode = { "n", "i" },
        desc = "Search project text",
      },
      {
        "<C-f>",
        function() require("telescope.builtin").current_buffer_fuzzy_find() end,
        mode = { "n", "i" },
        desc = "Search current buffer",
      },
      { "<leader>ff", "<Cmd>Telescope find_files<CR>", desc = "Find files" },
      { "<leader>fg", "<Cmd>Telescope live_grep<CR>", desc = "Search project text" },
      { "<leader>fb", "<Cmd>Telescope buffers<CR>", desc = "Find open buffers" },
      { "<leader>fh", "<Cmd>Telescope help_tags<CR>", desc = "Search help" },
    },
    config = function()
      local actions = require("telescope.actions")
      local function quit()
        vim.cmd("qall!")
      end
      local function save_file(prompt_bufnr)
        local picker = require("telescope.actions.state").get_current_picker(prompt_bufnr)
        vim.api.nvim_win_call(picker.original_win_id, function()
          vim.cmd("write")
        end)
      end
      require("telescope").setup({
        defaults = {
          prompt_prefix = "> ",
          selection_caret = "> ",
          get_selection_window = function()
            return require("config.file-windows").get() or 0
          end,
          mappings = {
            i = { ["<Esc>"] = actions.close, ["<C-c>"] = quit, ["<C-s>"] = save_file },
            n = { ["<Esc>"] = actions.close, ["<C-c>"] = quit, ["<C-s>"] = save_file },
          },
        },
      })
      require("telescope").load_extension("fzf")
    end,
  },
}
