# cppjieba: Chinese word segmentation library.
# Fetched to ~/.cache/thirdparty/cppjieba at configure time.

if(DEFINED _CPPJIEBA_LOADED)
  return()
endif()
set(_CPPJIEBA_LOADED ON)

include("${CMAKE_CURRENT_LIST_DIR}/FetchThirdParty.cmake")

set(_CPPJIEBA_GIT_REPO "https://gitee.com/spacemit-robotics/cppjieba.git")

fetch_thirdparty(NAME cppjieba
  GIT_REPO "${_CPPJIEBA_GIT_REPO}"
  OUT_SOURCE_DIR CPPJIEBA_DIR)

# The runtime can populate this cache with dictionaries but no submodules.
# Use cppjieba's gitlink, not the tip of the mirror or the upstream URL in .gitmodules.
set(_LIMONP_HEADER "${CPPJIEBA_DIR}/deps/limonp/include/limonp/Logging.hpp")
if(NOT EXISTS "${_LIMONP_HEADER}")
  if(_FETCH_TP_DISABLED OR NOT EXISTS "${CPPJIEBA_DIR}/.git")
    message(FATAL_ERROR "Missing ${_LIMONP_HEADER}. Provide the pinned limonp submodule in the cppjieba cache.")
  endif()
  execute_process(
    COMMAND git -c submodule.deps/limonp.url=https://gitee.com/spacemit-robotics/limonp.git
            submodule update --init -- deps/limonp
    WORKING_DIRECTORY "${CPPJIEBA_DIR}"
    RESULT_VARIABLE _limonp_result)
  if(NOT _limonp_result EQUAL 0 OR NOT EXISTS "${_LIMONP_HEADER}")
    message(FATAL_ERROR "Failed to prepare cppjieba's pinned limonp from Gitee")
  endif()
endif()
