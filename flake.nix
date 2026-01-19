{
  description = "rip star trek vids from disk";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs?ref=nixos-unstable";
  };

  outputs = {
    self,
    nixpkgs,
  }: let
    system = "x86_64-linux";
    pkgs = import nixpkgs {
      inherit system;
      config.allowUnfree = true;
    };
  in {
    devShells.${system}.default = pkgs.mkShell {
      buildInputs = with pkgs; [
        makemkv
        mkvtoolnix
        ffmpeg-full
        (python3.withPackages (python-pkgs:
          with python-pkgs; [
            opencv4Full
            numpy
            matplotlib
            pytesseract
          ]))
        jq
      ];
    };
  };
}
