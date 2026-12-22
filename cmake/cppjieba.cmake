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

set(_LIMONP_DIR "${CPPJIEBA_DIR}/deps/limonp")
set(_LIMONP_REPO "https://gitee.com/spacemit-robotics/limonp.git")

function(_cppjieba_git directory out)
  execute_process(COMMAND git ${ARGN} WORKING_DIRECTORY "${directory}"
    OUTPUT_VARIABLE output OUTPUT_STRIP_TRAILING_WHITESPACE RESULT_VARIABLE result)
  if(NOT result EQUAL 0)
    message(FATAL_ERROR "Cannot prepare cppjieba's limonp dependency: git ${ARGN}")
  endif()
  set(${out} "${output}" PARENT_SCOPE)
endfunction()

# A shared checkout may contain only runtime dictionaries or a stale submodule.
function(_cppjieba_check_limonp)
  _cppjieba_git("${CPPJIEBA_DIR}" pinned rev-parse --verify HEAD:deps/limonp)
  set(current "missing")
  if(EXISTS "${_LIMONP_DIR}/.git")
    _cppjieba_git("${_LIMONP_DIR}" current rev-parse --verify HEAD)
  endif()
  if(current STREQUAL pinned)
    return()
  endif()
  if(_FETCH_TP_DISABLED)
    message(FATAL_ERROR "Offline cppjieba needs limonp ${pinned}, found ${current}")
  endif()

  # An existing checkout may still have an upstream remote. Fetch only from the mirror.
  if(EXISTS "${_LIMONP_DIR}/.git")
    execute_process(COMMAND git cat-file -e "${pinned}^{commit}"
      WORKING_DIRECTORY "${_LIMONP_DIR}" RESULT_VARIABLE missing ERROR_QUIET)
    if(NOT missing EQUAL 0)
      _cppjieba_git("${_LIMONP_DIR}" ignored fetch --no-tags --no-recurse-submodules "${_LIMONP_REPO}" "${pinned}")
    endif()
  endif()
  _cppjieba_git("${CPPJIEBA_DIR}" ignored -c "submodule.deps/limonp.url=${_LIMONP_REPO}"
    submodule update --init --checkout --no-fetch -- deps/limonp)
  _cppjieba_git("${_LIMONP_DIR}" current rev-parse --verify HEAD)
  if(NOT current STREQUAL pinned)
    message(FATAL_ERROR "Expected limonp ${pinned}, found ${current}")
  endif()
endfunction()

if(EXISTS "${CPPJIEBA_DIR}/.git")
  _cppjieba_check_limonp()
endif()
if(NOT EXISTS "${_LIMONP_DIR}/include/limonp/Logging.hpp")
  message(FATAL_ERROR "Missing limonp headers. Provide the pinned submodule in the cppjieba cache.")
endif()
