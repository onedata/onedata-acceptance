Feature: Inventories multiple groups

  Background:
    Given initial users configuration in "onezone" Onezone service:
            - space-owner-user
            - user1
    And initial groups configuration in "onezone" Onezone service:
        group1:
          owner: user1
    And initial spaces configuration in "onezone" Onezone service:
        space1:
            owner: space-owner-user
            providers:
                - oneprovider-1:
                    storage: posix
                    size: 1000000
    And initial inventories configuration in "onezone" Onezone service:
        inventory1:
            owner: space-owner-user
            users:
              - user1
    
    And users opened [space_owner_browser, browser1] browsers' windows
    And users of [space_owner_browser, browser1] opened [Onezone, Onezone] page
    And users of [space_owner_browser, browser1] logged as [space-owner-user, user1] to [Onezone, Onezone] service

  Scenario: User belonging to large number of groups, that are subgroups of group belonging to inventory, can view all his membership paths
    When user1 creates groups group01, group02, group03, ..., group09, adds user1 to them and adds them as subgroups to group "group1" using REST

    And user of space_owner_browser sends a group invitation token for inventory "inventory1" to user of browser1
    And user of browser1 adds group "group1" to inventory using copied token

    Then user of browser1 sees inventory "inventory1" on inventory list
    And user of browser1 sees message about limit of displayed membership paths for user "user1" in inventory "inventory1" members subpage
    And user of browser1 sees following membership rows for user "user1" in inventory "inventory1" members subpage:
      - user1 -> group1 -> inventory1
      - at least one of:
          - user1 -> group01 -> group1 -> inventory1
          - user1 -> group02 -> group1 -> inventory1
