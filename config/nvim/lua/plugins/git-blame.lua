return {
  {
    "lewis6991/gitsigns.nvim",
    tag = "v0.9.0", -- Supports Neovim 0.9.5.
    pin = true,
    event = { "BufReadPre", "BufNewFile" },
    cmd = "Gitsigns",
    keys = {
      {
        "<leader>gb",
        function() require("gitsigns").blame_line({ full = true }) end,
        desc = "Show Git blame details for this line",
      },
      {
        "<leader>tb",
        function() require("gitsigns").toggle_current_line_blame() end,
        desc = "Toggle current-line Git blame",
      },
    },
    opts = {
      -- Keep the margin available for the clickable diagnostic letters.
      signcolumn = false,
      numhl = false,
      linehl = false,
      word_diff = false,
      current_line_blame = true,
      current_line_blame_opts = {
        delay = 1000,
        virt_text_pos = "eol",
        virt_text_priority = 10,
      },
      current_line_blame_formatter = "<author>, <author_time:%Y-%m-%d> — <summary>",
      preview_config = { border = "rounded" },
    },
  },
}
