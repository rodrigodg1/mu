ARG WORLD_IMAGE=munique/openmu@sha256:9df9ec309e6ae3dbeab1695f9923e6890c847db7ec8d4deb888927921599d3ab
FROM ${WORLD_IMAGE} AS runtime
FROM mcr.microsoft.com/dotnet/sdk:10.0.404@sha256:cf3f65c82e25016f002204a1940137934f5a368b4fa7084b6b744b08a4832eff AS build
WORKDIR /src
COPY --from=runtime /app/*.dll /references/
COPY Shared/ /src/
RUN dotnet build MUnique.OpenMU.Web.Shared.csproj -c Release -o /out --nologo
COPY Tests.csproj PlacementTests.cs /tests/
RUN dotnet run --project /tests/Tests.csproj -c Release --nologo
FROM runtime
COPY --from=build /out/MUnique.OpenMU.Web.Shared.dll /app/MUnique.OpenMU.Web.Shared.dll
COPY OPENMU-LICENSE.txt MU-LAN-LICENSE.txt /app/editor-licenses/
LABEL org.mu.lan.visual-editor="1"
