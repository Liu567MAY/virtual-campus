package com.virtualcampus.security;

import org.springframework.security.core.CredentialsContainer;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

import java.util.Collection;
import java.util.List;

public final class CampusUserDetails implements UserDetails, CredentialsContainer {
    private static final long serialVersionUID = 1L;
    private final long userId;
    private final String studentId;
    private String passwordHash;

    public CampusUserDetails(long userId, String studentId, String passwordHash) {
        this.userId = userId;
        this.studentId = studentId;
        this.passwordHash = passwordHash;
    }

    public long getUserId() { return userId; }
    @Override public String getUsername() { return studentId; }
    @Override public String getPassword() { return passwordHash; }
    @Override public Collection<? extends GrantedAuthority> getAuthorities() { return List.of(); }
    @Override public boolean isAccountNonExpired() { return true; }
    @Override public boolean isAccountNonLocked() { return true; }
    @Override public boolean isCredentialsNonExpired() { return true; }
    @Override public boolean isEnabled() { return true; }
    @Override public void eraseCredentials() { passwordHash = null; }
}
