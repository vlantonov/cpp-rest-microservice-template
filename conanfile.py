from conan import ConanFile
from conan.tools.cmake import CMakeDeps, CMakeToolchain, cmake_layout


class MicroserviceTemplate(ConanFile):
    name = "cpp-rest-microservice-template"
    version = "0.1.6"
    settings = "os", "compiler", "build_type", "arch"

    def layout(self):
        cmake_layout(self)

    def requirements(self):
        self.requires("drogon/1.9.5")
        self.requires("spdlog/1.14.1")
        self.requires("opentelemetry-cpp/1.16.1")
        self.requires("prometheus-cpp/1.2.4")
        self.requires("catch2/3.7.1")
        self.requires("fakeit/2.4.1")

        # Dependency hotfix: Drogon transitively pulls in util-linux-libuuid,
        # whose recipe pins a single kernel.org source URL. kernel.org's mirror
        # drops older *patch* tarballs once a newer patch in the same minor is
        # published, so the recipe default util-linux-libuuid/2.39.2
        # (v2.39/util-linux-2.39.2.tar.xz) now 404s and breaks `conan install`
        # in CI. Override to 2.41.2 — the current conan-center recipe whose
        # tarball is present on the mirror. libuuid's API/ABI is stable across
        # these versions, so this is a safe, source-only bump.
        self.requires("util-linux-libuuid/2.41.2", override=True)

    def configure(self):
        # Disable unused Drogon back-ends to reduce build time
        self.options["drogon"].with_orm        = False
        self.options["drogon"].with_redis      = False
        self.options["drogon"].with_sqlite3    = False
        self.options["drogon"].with_postgresql = False
        self.options["drogon"].with_mysql      = False

        # Use OTLP HTTP only — avoids pulling in gRPC + protobuf
        self.options["opentelemetry-cpp"].with_otlp_http = True
        self.options["opentelemetry-cpp"].with_otlp_grpc = False

        # core-only; MetricsController serves /metrics via Drogon (avoids port conflict)
        self.options["prometheus-cpp"].with_pull = False
        self.options["prometheus-cpp"].with_push = False

    def generate(self):
        deps = CMakeDeps(self)
        deps.generate()
        tc = CMakeToolchain(self)
        if self.settings.get_safe("compiler") == "gcc":
            # GCC does not accept -stdlib=; propagate the ABI flag directly.
            tc.blocks.remove("libcxx")
            libcxx = self.settings.get_safe("compiler.libcxx")
            abi_value = "1" if libcxx == "libstdc++11" else "0"
            tc.preprocessor_definitions["_GLIBCXX_USE_CXX11_ABI"] = abi_value
        tc.generate()
