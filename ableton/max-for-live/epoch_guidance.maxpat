{
  "patcher" : {
    "fileversion" : 1,
    "appversion" : {
      "major" : 8,
      "minor" : 6,
      "revision" : 0,
      "architecture" : "x64"
    },
    "classnamespace" : "box",
    "rect" : [ 50.0, 50.0, 900.0, 640.0 ],
    "bglocked" : 0,
    "openinpresentation" : 0,
    "default_fontsize" : 12.0,
    "default_fontface" : 0,
    "default_fontname" : "Arial",
    "gridonopen" : 0,
    "gridsize" : [ 15.0, 15.0 ],
    "gridsnaponopen" : 0,
    "toolbarvisible" : 1,
    "boxes" : [
      {
        "box" : {
          "id" : "title",
          "maxclass" : "comment",
          "text" : "Epoch Guidance (SSE)",
          "patching_rect" : [ 20.0, 12.0, 300.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "engine_label",
          "maxclass" : "comment",
          "text" : "Engine URL",
          "patching_rect" : [ 20.0, 40.0, 120.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "engine_url",
          "maxclass" : "message",
          "text" : "http://127.0.0.1:5040",
          "patching_rect" : [ 20.0, 62.0, 220.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "engine_set",
          "maxclass" : "newobj",
          "text" : "prepend setEngineUrl",
          "patching_rect" : [ 250.0, 62.0, 150.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "stage_label",
          "maxclass" : "comment",
          "text" : "Stage",
          "patching_rect" : [ 20.0, 96.0, 80.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "stage_menu",
          "maxclass" : "umenu",
          "patching_rect" : [ 20.0, 118.0, 180.0, 22.0 ],
          "items" : [ "production", ",", "mixing", ",", "mastering" ]
        }
      },
      {
        "box" : {
          "id" : "stage_set",
          "maxclass" : "newobj",
          "text" : "prepend setStage",
          "patching_rect" : [ 210.0, 118.0, 120.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "idea_label",
          "maxclass" : "comment",
          "text" : "One-line idea",
          "patching_rect" : [ 20.0, 152.0, 120.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "idea_edit",
          "maxclass" : "textedit",
          "patching_rect" : [ 20.0, 174.0, 420.0, 55.0 ],
          "text" : "dark minimal house, swung hats, intimate vocal hook"
        }
      },
      {
        "box" : {
          "id" : "idea_symbol",
          "maxclass" : "newobj",
          "text" : "tosymbol",
          "patching_rect" : [ 450.0, 174.0, 70.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "idea_set",
          "maxclass" : "newobj",
          "text" : "prepend setIdea",
          "patching_rect" : [ 530.0, 174.0, 120.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "vibes_label",
          "maxclass" : "comment",
          "text" : "Vibes (comma-separated)",
          "patching_rect" : [ 20.0, 242.0, 180.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "vibes_msg",
          "maxclass" : "message",
          "text" : "minimal, dark, swung",
          "patching_rect" : [ 20.0, 264.0, 320.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "vibes_set",
          "maxclass" : "newobj",
          "text" : "prepend setVibes",
          "patching_rect" : [ 350.0, 264.0, 130.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "refs_label",
          "maxclass" : "comment",
          "text" : "Refs (comma-separated)",
          "patching_rect" : [ 20.0, 296.0, 180.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "refs_msg",
          "maxclass" : "message",
          "text" : "swung minimal house, dark club track",
          "patching_rect" : [ 20.0, 318.0, 320.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "refs_set",
          "maxclass" : "newobj",
          "text" : "prepend setRefs",
          "patching_rect" : [ 350.0, 318.0, 120.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "constraints_label",
          "maxclass" : "comment",
          "text" : "Constraints / avoid (comma-separated)",
          "patching_rect" : [ 20.0, 350.0, 260.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "constraints_msg",
          "maxclass" : "message",
          "text" : "no big supersaws",
          "patching_rect" : [ 20.0, 372.0, 320.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "constraints_set",
          "maxclass" : "newobj",
          "text" : "prepend setConstraints",
          "patching_rect" : [ 350.0, 372.0, 170.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "audio_label",
          "maxclass" : "comment",
          "text" : "Audio path (optional, local WAV/AIFF/FLAC)",
          "patching_rect" : [ 20.0, 404.0, 330.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "audio_msg",
          "maxclass" : "message",
          "text" : "",
          "patching_rect" : [ 20.0, 426.0, 320.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "audio_set",
          "maxclass" : "newobj",
          "text" : "prepend setAudioPath",
          "patching_rect" : [ 350.0, 426.0, 160.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "run_btn",
          "maxclass" : "textbutton",
          "text" : "Generate",
          "patching_rect" : [ 20.0, 468.0, 120.0, 28.0 ]
        }
      },
      {
        "box" : {
          "id" : "run_msg",
          "maxclass" : "message",
          "text" : "run",
          "patching_rect" : [ 150.0, 471.0, 50.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "node",
          "maxclass" : "node.script",
          "patching_rect" : [ 540.0, 62.0, 240.0, 22.0 ],
          "text" : "epoch_sse_client.js"
        }
      },
      {
        "box" : {
          "id" : "route",
          "maxclass" : "newobj",
          "text" : "route status pass item error",
          "patching_rect" : [ 540.0, 96.0, 220.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "status_print",
          "maxclass" : "message",
          "text" : "status",
          "patching_rect" : [ 540.0, 128.0, 340.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "out_label",
          "maxclass" : "comment",
          "text" : "Output",
          "patching_rect" : [ 540.0, 160.0, 80.0, 20.0 ]
        }
      },
      {
        "box" : {
          "id" : "out_edit",
          "maxclass" : "textedit",
          "patching_rect" : [ 540.0, 182.0, 340.0, 350.0 ]
        }
      },
      {
        "box" : {
          "id" : "fmt_item",
          "maxclass" : "newobj",
          "text" : "sprintf %s\\n%s\\nWhere: %s\\n----",
          "patching_rect" : [ 540.0, 540.0, 280.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "append",
          "maxclass" : "newobj",
          "text" : "prepend append",
          "patching_rect" : [ 540.0, 566.0, 120.0, 22.0 ]
        }
      },
      {
        "box" : {
          "id" : "loadbang",
          "maxclass" : "newobj",
          "text" : "loadbang",
          "patching_rect" : [ 420.0, 62.0, 60.0, 22.0 ]
        }
      }
    ],
    "lines" : [
      { "patchline" : { "source" : [ "engine_url", 0 ], "destination" : [ "engine_set", 0 ] } },
      { "patchline" : { "source" : [ "engine_set", 0 ], "destination" : [ "node", 0 ] } },
      { "patchline" : { "source" : [ "stage_menu", 1 ], "destination" : [ "stage_set", 0 ] } },
      { "patchline" : { "source" : [ "stage_set", 0 ], "destination" : [ "node", 0 ] } },
      { "patchline" : { "source" : [ "idea_edit", 0 ], "destination" : [ "idea_symbol", 0 ] } },
      { "patchline" : { "source" : [ "idea_symbol", 0 ], "destination" : [ "idea_set", 0 ] } },
      { "patchline" : { "source" : [ "idea_set", 0 ], "destination" : [ "node", 0 ] } },
      { "patchline" : { "source" : [ "vibes_msg", 0 ], "destination" : [ "vibes_set", 0 ] } },
      { "patchline" : { "source" : [ "vibes_set", 0 ], "destination" : [ "node", 0 ] } },
      { "patchline" : { "source" : [ "refs_msg", 0 ], "destination" : [ "refs_set", 0 ] } },
      { "patchline" : { "source" : [ "refs_set", 0 ], "destination" : [ "node", 0 ] } },
      { "patchline" : { "source" : [ "constraints_msg", 0 ], "destination" : [ "constraints_set", 0 ] } },
      { "patchline" : { "source" : [ "constraints_set", 0 ], "destination" : [ "node", 0 ] } },
      { "patchline" : { "source" : [ "audio_msg", 0 ], "destination" : [ "audio_set", 0 ] } },
      { "patchline" : { "source" : [ "audio_set", 0 ], "destination" : [ "node", 0 ] } },

      { "patchline" : { "source" : [ "run_btn", 0 ], "destination" : [ "run_msg", 0 ] } },
      { "patchline" : { "source" : [ "run_msg", 0 ], "destination" : [ "node", 0 ] } },

      { "patchline" : { "source" : [ "node", 0 ], "destination" : [ "route", 0 ] } },
      { "patchline" : { "source" : [ "route", 0 ], "destination" : [ "status_print", 0 ] } },
      { "patchline" : { "source" : [ "route", 2 ], "destination" : [ "fmt_item", 0 ] } },
      { "patchline" : { "source" : [ "fmt_item", 0 ], "destination" : [ "append", 0 ] } },
      { "patchline" : { "source" : [ "append", 0 ], "destination" : [ "out_edit", 0 ] } },

      { "patchline" : { "source" : [ "loadbang", 0 ], "destination" : [ "engine_url", 0 ] } },
      { "patchline" : { "source" : [ "loadbang", 0 ], "destination" : [ "vibes_msg", 0 ] } },
      { "patchline" : { "source" : [ "loadbang", 0 ], "destination" : [ "refs_msg", 0 ] } },
      { "patchline" : { "source" : [ "loadbang", 0 ], "destination" : [ "constraints_msg", 0 ] } },
      { "patchline" : { "source" : [ "loadbang", 0 ], "destination" : [ "stage_menu", 0 ] } }
    ]
  }
}

